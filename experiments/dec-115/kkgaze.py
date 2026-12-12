"""Run the kkrausse calibration-conditioned gaze models offline on DEC-39 pilot videos.

The models (https://github.com/kkrausse/gaze, weights on Hugging Face) take a levelled window around both eyes,
31 geometry numbers and the tokens of a few calibration frames, and predict the gaze point on the screen in mm.
This module ports the browser demo's window cut (demo/src/gaze/window.ts) and context handling (model.ts,
calib.ts) to Python with OpenCV and onnxruntime. One CSV row per video frame, one column group per
calibration block found in the pilot JSON.
"""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RECORDINGS = HERE.parent / "dec-39" / "rec"
MODELS = HERE / "models" / "kkrausse"
FACE_TASK = MODELS / "face_landmarker.task"
# Outer and inner eye corners (33, 133, 362, 263) and mouth corners (61, 291), the demo's LM6 order.
LANDMARKS = [33, 133, 362, 263, 61, 291]
CORNER_SPAN = 640
CORNER_GRID = [0, 2, 6, 8]
# MacBook Pro 16.2 inch: 3456 device px across 345.6 mm at device pixel ratio 2, so 0.2 mm per CSS px.
MM_PER_CSS_PX = 0.2


def self_test():
    """Check window geometry, context order and the mm <-> page conversion on synthetic values."""
    geometry = {"stripW": 1056, "stripH": 368, "winW": 768, "winH": 252, "dy": 0}
    corners = np.array([[800, 500], [860, 502], [940, 504], [1000, 506], [850, 650], [950, 652]], float)
    place = placement(corners, geometry)
    window_points = apply(place["matrix"], corners)
    # Outer corners end level and CORNER_SPAN layout px apart, centred on the window.
    np.testing.assert_allclose(window_points[3, 1], window_points[0, 1], atol=1e-6)
    np.testing.assert_allclose(window_points[3, 0] - window_points[0, 0], CORNER_SPAN, rtol=1e-3)
    # Pixel-centre convention: the corner centre lands half a layout px right and down of the window centre.
    half_px = 0.5 * np.array(place["scale"])
    np.testing.assert_allclose(window_points[:4].mean(0), np.array([383.5, 125.5]) + half_px, atol=1e-6)
    aux = aux_vector(place, corners, geometry, (1080, 1920, 3))
    assert aux.dtype == np.float32
    # aux uses continuous layout coordinates, without the pixel-centre shift of the warp.
    continuous_x = window_points[[0, 3], 0] - (half_px[0] - 0.5)
    np.testing.assert_allclose(aux[[12, 18]], continuous_x / 768 - 0.5, atol=1e-5)
    assert not aux[:12].any() and not aux[24:27].any()
    np.testing.assert_allclose(aux[30], place["roll"], atol=1e-7)
    dots = [{"grid": grid, "mm": (grid % 3 * 10.0, grid // 3 * 7.0)} for grid in [4, 0, 1, 2, 3, 5, 6, 7, 8]]
    order = context_order(dots)
    assert [dots[i]["grid"] for i in order[:4]] == CORNER_GRID
    assert dots[order[4]]["grid"] == 4
    page = (1728, 1084)
    millimetres = page_to_mm(np.array([[100.0, 900.0]]), page)
    np.testing.assert_allclose(mm_to_page(millimetres, page), [[100, 900]])
    assert millimetres[0, 0] > 0, "x is mirrored: the page left is positive"


def placement(lm6, geometry):
    """Return the camera px -> window px affine and the values the aux vector needs (window.ts)."""
    strip_w, strip_h = geometry["stripW"], geometry["stripH"]
    win_w, win_h = geometry["winW"], geometry["winH"]
    vector = lm6[3] - lm6[0]
    if vector[0] < 0:
        vector = -vector
    roll = float(np.float32(np.arctan2(vector[1], vector[0])))
    span = float(np.hypot(*(lm6[3] - lm6[0])))
    scale = CORNER_SPAN * (strip_w - 32) / 1024 / span
    centre_x, centre_y = lm6[:4].mean(0)
    # Python's round() is half to even, as the demo's pyRound.
    box_w, box_h = max(1, round(strip_w / scale)), max(1, round(strip_h / scale))
    cos, sin = np.cos(roll), np.sin(roll)
    scale_x, scale_y = strip_w / box_w, strip_h / box_h
    offset_x = (strip_w - win_w) // 2
    offset_y = min(max((strip_h - win_h) // 2 + geometry["dy"], 0), strip_h - win_h)
    shift_x = box_w / 2 - (cos * centre_x + sin * centre_y)
    shift_y = box_h / 2 - (-sin * centre_x + cos * centre_y)
    matrix = np.array(
        [
            [scale_x * cos, scale_x * sin, scale_x * shift_x + 0.5 * scale_x - 0.5 - offset_x],
            [-scale_y * sin, scale_y * cos, scale_y * shift_y + 0.5 * scale_y - 0.5 - offset_y],
        ]
    )
    return {
        "roll": roll,
        "centre": (centre_x, centre_y),
        "box": (box_w, box_h),
        "rotation": (cos, sin),
        "scale": (scale_x, scale_y),
        "offset": (offset_x, offset_y),
        "matrix": matrix,
    }


def apply(matrix, points):
    """Map N x 2 points with a 2 x 3 affine."""
    return points @ matrix[:, :2].T + matrix[:, 2]


def cut(frame_rgb, lm6, geometry):
    """Cut the RGB eye window and the 31-number aux vector for one frame."""
    import cv2

    place = placement(lm6, geometry)
    matrix = place["matrix"]
    smallest = min(np.abs(matrix[0, :2]).sum(), np.abs(matrix[1, :2]).sum())
    if smallest < 1:
        # ponytail: only the enlarging path is ported; webcams at laptop distance enlarge (scale ~2-9).
        raise ValueError(f"Eye window would shrink the frame (scale {smallest:.2f}); port the 2x area path")
    size = (geometry["winW"], geometry["winH"])
    image = cv2.warpAffine(frame_rgb, matrix, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    return image, aux_vector(place, lm6, geometry, frame_rgb.shape)


def aux_vector(place, lm6, geometry, frame_shape):
    """Landmarks in window coordinates, window position and log scale, and the removed roll (window.ts)."""
    centre_x, centre_y = place["centre"]
    box_w, box_h = place["box"]
    cos, sin = place["rotation"]
    scale_x, scale_y = place["scale"]
    offset_x, offset_y = place["offset"]
    aux = np.zeros(31, np.float32)
    for index, (x, y) in enumerate(lm6):
        dx, dy = x - centre_x, y - centre_y
        layout_x = np.float32((cos * dx + sin * dy + box_w / 2) * scale_x)
        layout_y = np.float32((-sin * dx + cos * dy + box_h / 2) * scale_y)
        aux[12 + 2 * index] = (layout_x - offset_x) / geometry["winW"] - 0.5
        aux[13 + 2 * index] = (layout_y - offset_y) / geometry["winH"] - 0.5
    window_x = np.float32(centre_x - box_w / 2) + (offset_x + geometry["winW"] / 2) / np.float32(scale_x)
    window_y = np.float32(centre_y - box_h / 2) + (offset_y + geometry["winH"] / 2) / np.float32(scale_y)
    aux[27] = window_x / frame_shape[1] - 0.5
    aux[28] = window_y / frame_shape[0] - 0.5
    aux[29] = np.log(np.float32((np.float32(scale_x) + np.float32(scale_y)) / 2))
    aux[30] = place["roll"]
    return aux


def context_order(dots):
    """Order calibration dots as the demo does: corners in grid order, then farthest-point (calib.ts)."""
    by_grid = sorted(range(len(dots)), key=lambda index: dots[index]["grid"])
    labels = np.array([dots[index]["mm"] for index in range(len(dots))], np.float32)
    picked = [index for index in by_grid if dots[index]["grid"] in CORNER_GRID] or by_grid[:1]
    nearest = np.array([min(np.linalg.norm(labels[i] - labels[p]) for p in picked) for i in by_grid])
    while len(picked) < len(by_grid):
        farthest = int(np.argmax(nearest))
        picked.append(by_grid[farthest])
        nearest = np.minimum(nearest, np.linalg.norm(labels[by_grid] - labels[by_grid[farthest]], axis=1))
    return picked


def page_to_mm(points, page, scale=MM_PER_CSS_PX):
    """Page px -> model mm from the page centre; x mirrored (+x is the user's left), y down."""
    width, height = page
    return np.c_[-(points[:, 0] - width / 2), points[:, 1] - height / 2] * scale


def mm_to_page(millimetres, page, scale=MM_PER_CSS_PX):
    """Model mm -> page px, the inverse of page_to_mm."""
    width, height = page
    return np.c_[width / 2 - millimetres[:, 0] / scale, height / 2 + millimetres[:, 1] / scale]


class GazeModel:
    """One kkrausse model: the per-frame graph (xattn) and the calibration graph (kv)."""

    def __init__(self, folder, providers, threads=0):
        """Load both fp32 graphs from a model folder and pack the empty context; threads 0 = all cores."""
        import onnxruntime

        self.info = json.loads((folder / "model.json").read_text())
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
        frame_file = folder / self.info["files"]["fp32"]["file"]
        context_file = folder / self.info["kv_files"]["fp32"]["file"]
        if providers == ["mps"]:
            import kkmps

            self.frame = kkmps.Session(frame_file)
            providers = ["CPUExecutionProvider"]
        else:
            self.frame = onnxruntime.InferenceSession(str(frame_file), options, providers=providers)
        self.calibration = onnxruntime.InferenceSession(str(context_file), options, providers=providers)
        self.slots = self.info["K"]
        self.empty = self.context([], [])

    def context(self, tokens, millimetres):
        """Pack up to K calibration frames' tokens and their dots (mm) into the cross-attention context."""
        count = min(self.slots, len(tokens))
        shape = (self.slots, self.info["cal_tokens"], self.info["feat_dim"])
        packed = np.zeros(shape, np.float32)
        labels = np.zeros((self.slots, 2), np.float32)
        keep = np.zeros(self.slots, np.float32)
        for slot in range(count):
            packed[slot] = tokens[slot].reshape(shape[1:])
            # The demo feeds raw mm here (model.ts pack), although the README says mm / 100.
            labels[slot] = np.asarray(millimetres[slot])
            keep[slot] = 1
        keys, values, box = self.calibration.run(
            ["ctx_k", "ctx_v", "box"], {"ctx_cal": packed, "ctx_mm": labels, "ctx_keep": keep}
        )
        return {"ctx_k": keys, "ctx_v": values, "ctx_keep": keep[None], "ctx_box": box.reshape(1, 2, 2)}

    def run(self, image, aux, context, scale_reference=None):
        """Predict one frame: gaze mm, per-axis spread in mm and this frame's calibration tokens."""
        aux = aux.copy()
        if self.info.get("aux_scale_rel") and scale_reference is not None:
            aux[29] -= scale_reference
        feeds = {"img": image[None].astype(np.float32), "aux": aux[None], **context}
        gaze, prob_x, prob_y, tokens = self.frame.run(["mm", "px", "py", "cal"], feeds)
        box = context["ctx_box"].reshape(4)
        spread = []
        for axis, probabilities in ((0, prob_x), (1, prob_y)):
            centres = np.asarray(self.info["bin_centres"]["xy"[axis]]) * box[2 + axis] * 100
            weights = probabilities.reshape(-1)
            mean = (weights * centres).sum()
            spread.append(np.sqrt((weights * (centres - mean) ** 2).sum()))
        return gaze.reshape(2), np.array(spread), tokens


def calibration_blocks(events):
    """Group calibration events into blocks of nine consecutive targets."""
    blocks, current = [], []
    for event in events:
        if event["set"] == "calib":
            current.append(event)
            if len(current) == 9:
                blocks.append(current)
                current = []
        elif current:
            raise ValueError("Calibration block interrupted")
    return blocks


def grid_index(event):
    """Row-major 3x3 grid index of a calibration target at 10/50/90 % of the page."""
    return round((event["fy"] - 0.1) / 0.4) * 3 + round((event["fx"] - 0.1) / 0.4)


def windows_of(video, geometry, limit):
    """Decode frames; return times (ms from the first frame) and (eye window, aux) per frame, None without a face."""
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(FACE_TASK)),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
    )
    capture = cv2.VideoCapture(str(video))
    times, windows = [], []
    first = None
    last_millis = -1
    with vision.FaceLandmarker.create_from_options(options) as landmarker:
        while not limit or len(times) < limit:
            ok, frame = capture.read()
            if not ok:
                break
            stamp = capture.get(cv2.CAP_PROP_POS_MSEC)
            first = stamp if first is None else first
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # VIDEO mode tracks across frames and needs strictly increasing integer timestamps.
            # EOTT repeats PTS values; bump each repeat by 1 ms only for the tracker, not for our timestamps.
            millis = max(round(stamp - first), last_millis + 1)
            last_millis = millis
            result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), millis)
            face = result.face_landmarks[0] if result.face_landmarks else None
            height, width = rgb.shape[:2]
            if face is None:
                windows.append(None)
            else:
                points = np.array([[face[k].x * width, face[k].y * height] for k in LANDMARKS])
                windows.append(cut(rgb, points, geometry))
            times.append(round(stamp - first, 1))
    capture.release()
    return np.array(times), windows


def nearest_frame(times, found, moment):
    """Index of the frame with a face that is closest in time to moment (ms)."""
    candidates = np.flatnonzero(found)
    return int(candidates[np.argmin(np.abs(times[candidates] - moment))])


def pilot_dots(block, page):
    """Calibration dots of one pilot block: grid index, frame moment (middle of the usable window) and mm."""
    dots = []
    for event in block:
        position = np.array([[event["fx"] * page[0], event["fy"] * page[1]]])
        moment = (event["use_from_ms"] + event["offset_ms"]) / 2
        dots.append({"grid": grid_index(event), "moment": moment, "mm": page_to_mm(position, page)[0]})
    return dots


def build_context(model, times, windows, found, dots):
    """Run each dot's frame and pack the tokens as the model's calibration context."""
    if model.slots == 4:
        dots = [dot for dot in dots if dot["grid"] in CORNER_GRID]
    frames = [nearest_frame(times, found, dot["moment"]) for dot in dots]
    corner_scales = [
        windows[frame][1][29] for dot, frame in zip(dots, frames, strict=True) if dot["grid"] in CORNER_GRID
    ]
    scale_reference = float(np.mean(corner_scales))
    tokens = [model.run(*windows[frame], model.empty, scale_reference)[2] for frame in frames]
    order = context_order(dots)
    context = model.context([tokens[i] for i in order], [dots[i]["mm"] for i in order])
    return context, scale_reference


def process(video, model_name, providers, limit, threads):
    """Predict every frame of one pilot video under each of its calibration blocks; write a CSV."""
    meta = json.loads(video.with_suffix(".json").read_text())
    page = (meta["screen"]["view_w"], meta["screen"]["view_h"])
    model = GazeModel(MODELS / model_name, providers, threads)
    started = time.perf_counter()
    times, windows = windows_of(video, model.info["window"], limit)
    found = np.array([window is not None for window in windows])
    detected = time.perf_counter()
    blocks = [block for block in calibration_blocks(meta["events"]) if block[-1]["offset_ms"] <= times[-1]]
    contexts = [build_context(model, times, windows, found, pilot_dots(block, page)) for block in blocks]
    columns = ["t_ms"]
    for index in range(len(blocks)):
        columns += [f"x{index}", f"y{index}", f"sx{index}", f"sy{index}"]
    rows = []
    for frame_index, stamp in enumerate(times):
        row = [stamp]
        for context, scale_reference in contexts:
            if windows[frame_index] is None:
                row += [""] * 4
                continue
            image, aux = windows[frame_index]
            gaze, spread, _ = model.run(image, aux, context, scale_reference)
            percent = mm_to_page(gaze[None], page)[0] / page * 100
            row += [*np.round(percent, 3), *np.round(spread / MM_PER_CSS_PX / page * 100, 3)]
        rows.append(row)
    finished = time.perf_counter()
    path = HERE / "rec" / f"{video.stem}-kk-{model_name}.csv"
    with path.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(columns)
        writer.writerows(rows)
    minutes = (times[-1] - times[0]) / 60000
    print(
        video.stem,
        model_name,
        f"frames {len(times)} faces {found.sum()} blocks {len(blocks)}",
        f"landmarks+cut {detected - started:.1f} s, model {finished - detected:.1f} s,",
        f"{(finished - detected) / max(1, found.sum() * len(blocks)) * 1000:.1f} ms/frame/block,",
        f"{(finished - started) / minutes:.1f} s per recorded minute",
        flush=True,
    )


def main():
    """Process pilot videos with one model."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--model", default="gaze-nc", choices=["gaze-nc", "gaze"])
    parser.add_argument("--provider", default="CPUExecutionProvider")
    parser.add_argument("--threads", type=int, default=0, help="CPU threads for onnxruntime (0 = all)")
    # --provider mps runs the per-frame graph on the Apple GPU (kkmps.py).
    parser.add_argument("--limit", type=int, default=0, help="Only the first N frames (speed checks)")
    parser.add_argument("videos", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide pilot videos from experiments/dec-39/rec")
    for video in args.videos:
        process(video, args.model, [args.provider], args.limit, args.threads)


if __name__ == "__main__":
    main()
