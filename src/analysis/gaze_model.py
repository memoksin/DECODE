"""Eye crop and ONNX inference from the DEC-115 port of https://github.com/kkrausse/gaze."""

import json
from pathlib import Path

import numpy as np

MODELS = Path(__file__).resolve().parent / "models"
PILOT_MODELS = Path(__file__).resolve().parents[2] / "experiments/dec-115/models/kkrausse"


def model_path(name):
    """Use a local installation first, then the existing DEC-115 weights."""
    local = MODELS / name
    return local if local.exists() else PILOT_MODELS / name


# Outer and inner eye corners (33, 133, 362, 263) and mouth corners (61, 291), the demo's LM6 order.
LANDMARKS = [33, 133, 362, 263, 61, 291]
CORNER_SPAN = 640
CORNER_GRID = [0, 2, 6, 8]


def placement(lm6, geometry):
    """Return the camera px -> window px affine and the values the aux vector needs (window.ts)."""
    strip_w, strip_h = geometry["stripW"], geometry["stripH"]
    win_w, win_h = geometry["winW"], geometry["winH"]
    vector = lm6[3] - lm6[0]
    if vector[0] < 0:
        vector = -vector
    roll = float(np.float32(np.arctan2(vector[1], vector[0])))
    span = float(np.hypot(*(lm6[3] - lm6[0])))
    if not np.isfinite(lm6).all() or span <= 0:
        raise ValueError("Invalid eye landmarks")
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


def cut(frame_rgb, lm6, geometry):
    """Cut the RGB eye window and the 31-number aux vector for one frame."""
    import cv2

    place = placement(lm6, geometry)
    matrix = place["matrix"]
    smallest = min(np.abs(matrix[0, :2]).sum(), np.abs(matrix[1, :2]).sum())
    if smallest < 1:
        # DEC-115 validated enlarged laptop eye crops only.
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


class GazeModel:
    """gaze-nc: the per-frame graph (xattn) and the calibration graph (kv)."""

    def __init__(self, folder, providers, threads=0):
        """Load both fp32 graphs from a model folder and pack the empty context; threads 0 = all cores."""
        import onnxruntime

        self.info = json.loads((folder / "model.json").read_text(encoding="utf-8"))
        if self.info["K"] != 9 or self.info.get("aux_scale_rel"):
            raise ValueError("Expected the nine-point gaze-nc model")
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
        frame_file = folder / self.info["files"]["fp32"]["file"]
        context_file = folder / self.info["kv_files"]["fp32"]["file"]
        self.frame = onnxruntime.InferenceSession(str(frame_file), options, providers=providers)
        self.calibration = onnxruntime.InferenceSession(str(context_file), options, providers=providers)
        self.slots = self.info["K"]
        self.empty = self._pack([], [])

    def context(self, samples):
        """Encode one eye crop per calibration dot, corners first."""
        order = context_order(samples)
        tokens = [self._run(samples[i]["eye"], self.empty, "cal") for i in order]
        return self._pack(tokens, [samples[i]["mm"] for i in order])

    def predict(self, eye, context):
        """Return the gaze point in model millimetres."""
        point = self._run(eye, context, "mm").reshape(2)
        if not np.isfinite(point).all():
            raise ValueError("gaze-nc returned an invalid point")
        return point

    def _run(self, eye, context, output):
        """Request only the output needed for this phase."""
        image, aux = eye
        inputs = {"img": image[None].astype(np.float32), "aux": aux[None], **context}
        return self.frame.run([output], inputs)[0]

    def _pack(self, tokens, millimetres):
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
