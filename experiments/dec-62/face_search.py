"""Try three cheaper face searches for L2CS-Net and compare them with the full search.

L2CS spends most of each frame in RetinaFace, which scans the whole 1080p frame.
The face moves little between frames, so the search can be made smaller:

    full       RetinaFace on the whole frame (the current method, the reference)
    downscale  RetinaFace on the frame shrunk to DOWNSCALE_WIDTH, box scaled back
    roi        RetinaFace only in a window around the last box, resized to ROI_SIZE;
               full search when it finds no face
    reuse      full search every REUSE_EVERY frames, the last box in between

Every method crops the face from the full-resolution frame and runs the same gaze model.
Output per method: ms per frame for the face search, face-found rate, and the gaze angle
difference from the full method on the same frame. With --gaze-out, each method also writes a
pilot.html-style gaze CSV, so dec-84/accuracy.py can score it against the known screen points.

Usage:
    uv run --project experiments/dec-45 python experiments/dec-62/face_search.py VIDEO --device mps
    python3 experiments/dec-62/face_search.py --test
"""

import argparse
import statistics
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = ("full", "downscale", "roi", "reuse")
DOWNSCALE_WIDTH = 640
ROI_MARGIN = 0.5  # window = last box grown by half its size on every side (2x width and height)
ROI_SIZE = 320  # fixed window size: on MPS every new input shape triggers a slow recompile
REUSE_EVERY = 10
MIN_SCORE = 0.5  # same confidence threshold as the DEC-45 pipeline
WARMUP_FRAMES = 5


def grow_box(box, margin, width, height):
    """Grow a box by `margin` of its size on each side, clipped to the frame. Returns ints."""
    x_min, y_min, x_max, y_max = box
    pad_x = (x_max - x_min) * margin
    pad_y = (y_max - y_min) * margin
    return (
        max(0, int(x_min - pad_x)),
        max(0, int(y_min - pad_y)),
        min(width, int(x_max + pad_x)),
        min(height, int(y_max + pad_y)),
    )


def largest_face(faces, scale=1.0, offset_x=0, offset_y=0, scale_y=None):
    """Pick the largest face above MIN_SCORE and map its box to full-frame pixels.

    `scale` maps x (and y, unless `scale_y` is given) from detector pixels to frame pixels.
    """
    scale_y = scale if scale_y is None else scale_y
    best_box, best_area = None, 0.0
    for box, _landmarks, score in faces or []:
        if score < MIN_SCORE:
            continue
        x_min, y_min, x_max, y_max = (float(value) for value in box[:4])
        area = (x_max - x_min) * (y_max - y_min)
        if area > best_area:
            best_area = area
            best_box = (
                x_min * scale + offset_x,
                y_min * scale_y + offset_y,
                x_max * scale + offset_x,
                y_max * scale_y + offset_y,
            )
    return best_box


def angle_difference(reference, other):
    """Largest of |pitch difference| and |yaw difference|, in degrees."""
    return max(abs(reference[0] - other[0]), abs(reference[1] - other[1]))


def percentile(values, share):
    """Value below which `share` of the sorted values fall (nearest rank)."""
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(share * len(ordered)))
    return ordered[index]


class FaceSearch:
    """Face search state for one method across consecutive frames."""

    def __init__(self, detector, method):
        """Keep the detector and remember the last box between frames."""
        self.detector = detector
        self.method = method
        self.last_box = None
        self.frames_since_search = 0
        self.full_searches = 0

    def full(self, frame):
        """RetinaFace on the whole frame."""
        self.full_searches += 1
        return largest_face(self.detector(frame))

    def downscale(self, frame):
        """RetinaFace on a smaller copy of the frame."""
        import cv2

        height, width = frame.shape[:2]
        scale = width / DOWNSCALE_WIDTH
        small = cv2.resize(frame, (DOWNSCALE_WIDTH, round(height / scale)), interpolation=cv2.INTER_AREA)
        return largest_face(self.detector(np.ascontiguousarray(small)), scale=scale)

    def roi(self, frame):
        """RetinaFace in a window around the last box; full search if there is no box or no face."""
        if self.last_box is not None:
            height, width = frame.shape[:2]
            x_min, y_min, x_max, y_max = grow_box(self.last_box, ROI_MARGIN, width, height)
            import cv2

            window = cv2.resize(frame[y_min:y_max, x_min:x_max], (ROI_SIZE, ROI_SIZE), interpolation=cv2.INTER_AREA)
            box = largest_face(
                self.detector(window),
                scale=(x_max - x_min) / ROI_SIZE,
                scale_y=(y_max - y_min) / ROI_SIZE,
                offset_x=x_min,
                offset_y=y_min,
            )
            if box is not None:
                return box
        return self.full(frame)  # no box yet, or the face left the window

    def reuse(self, frame):
        """Full search every REUSE_EVERY frames; the last box in between, while there is one."""
        if self.last_box is not None and self.frames_since_search < REUSE_EVERY:
            self.frames_since_search += 1
            return self.last_box
        self.frames_since_search = 1
        return self.full(frame)

    def find(self, frame):
        """Return the face box for this frame (or None) and update the state."""
        box = getattr(self, self.method)(frame)
        self.last_box = box
        return box


def gaze_from_box(pipe, frame, box):
    """Crop the face like l2cs.Pipeline.step does and return (pitch, yaw) in degrees."""
    import cv2

    x_min, y_min = max(0, int(box[0])), max(0, int(box[1]))
    x_max, y_max = int(box[2]), int(box[3])
    face = cv2.cvtColor(frame[y_min:y_max, x_min:x_max], cv2.COLOR_BGR2RGB)
    face = cv2.resize(face, (224, 224))
    pitch, yaw = pipe.predict_gaze(np.stack([face]))
    return float(np.degrees(pitch[0])), float(np.degrees(yaw[0]))


def run(video, device_name, max_frames):
    """Run all methods frame by frame on one video and collect timings and angles."""
    import cv2

    sys.path.insert(0, str(HERE))
    import timing

    pipe = timing.load_pipeline(device_name)
    searches = {method: FaceSearch(pipe.detector, method) for method in METHODS}
    search_seconds = {method: [] for method in METHODS}
    gaze_seconds = []
    angles = {method: [] for method in METHODS}
    times_ms = []
    capture = cv2.VideoCapture(str(video))
    frame_index, first_time_ms = 0, None
    while max_frames <= 0 or frame_index < max_frames + WARMUP_FRAMES:
        frame_ok, frame = capture.read()
        if not frame_ok:
            break
        frame_time_ms = capture.get(cv2.CAP_PROP_POS_MSEC)
        if first_time_ms is None:
            first_time_ms = frame_time_ms
        times_ms.append(round(frame_time_ms - first_time_ms, 1))  # same clock as dec-84/fixations.py
        for method in METHODS:
            started = time.perf_counter()
            box = searches[method].find(frame)
            searched = time.perf_counter()
            angle = gaze_from_box(pipe, frame, box) if box is not None else None
            if frame_index >= WARMUP_FRAMES:
                search_seconds[method].append(searched - started)
                if method == "full" and box is not None:
                    gaze_seconds.append(time.perf_counter() - searched)
            angles[method].append(angle)
        frame_index += 1
    capture.release()
    if frame_index <= WARMUP_FRAMES:
        sys.exit(f"could not read enough frames from {video}")
    return searches, search_seconds, gaze_seconds, angles, times_ms


def write_gaze_csvs(video, out_dir, angles, times_ms):
    """Per method: copy the recording's .json and write <stem>-<method>-gaze.csv into out_dir.

    Score each with `accuracy.py out_dir/<stem>-<method>.webm`: accuracy.py reads only the
    .json and -gaze.csv next to that path, so the video itself is not copied.
    """
    import csv
    import shutil

    out_dir.mkdir(parents=True, exist_ok=True)
    for method in METHODS:
        stem = f"{video.stem}-{method}"
        shutil.copyfile(video.with_suffix(".json"), out_dir / f"{stem}.json")
        with open(out_dir / f"{stem}-gaze.csv", "w", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["t_ms", "yaw", "pitch"])
            for time_ms, angle in zip(times_ms, angles[method], strict=True):
                writer.writerow([time_ms, angle[1], angle[0]] if angle else [time_ms, "", ""])


def report(video, device_name, searches, search_seconds, gaze_seconds, angles):
    """Print one Markdown table row per method."""
    frames = len(angles["full"])
    gaze_ms = 1000 * statistics.median(gaze_seconds)
    print(f"video {Path(video).name}, device {device_name}, {frames} frames")
    print(f"gaze model alone: median {gaze_ms:.1f} ms")
    print(
        "| method | search ms (median) | search + gaze ms | face found % | full searches | angle diff median / p95 / max (deg) | frames > 1 deg % |"
    )
    print("|---|---|---|---|---|---|---|")
    for method in METHODS:
        search_ms = 1000 * statistics.median(search_seconds[method])
        found = sum(angle is not None for angle in angles[method])
        differences = [
            angle_difference(reference, other)
            for reference, other in zip(angles["full"], angles[method], strict=True)
            if reference is not None and other is not None
        ]
        over_one = 100 * sum(difference > 1 for difference in differences) / max(len(differences), 1)
        print(
            f"| {method} | {search_ms:.1f} | {search_ms + gaze_ms:.1f} | {100 * found / frames:.1f} "
            f"| {searches[method].full_searches} | {statistics.median(differences):.3f} / "
            f"{percentile(differences, 0.95):.3f} / {max(differences):.3f} | {over_one:.1f} |"
        )


def selftest():
    """Check the box and statistics helpers without any model."""
    assert grow_box((100, 100, 200, 300), 0.5, 1920, 1080) == (50, 0, 250, 400)
    assert grow_box((0, 0, 1920, 1080), 0.5, 1920, 1080) == (0, 0, 1920, 1080)

    faces = [
        (np.array([0, 0, 10, 10]), None, 0.9),
        (np.array([0, 0, 50, 50]), None, 0.3),  # biggest, but below MIN_SCORE
        (np.array([10, 10, 30, 30]), None, 0.8),
    ]
    assert largest_face(faces) == (10.0, 10.0, 30.0, 30.0)
    assert largest_face(faces, scale=2.0, offset_x=5, offset_y=7) == (25.0, 27.0, 65.0, 67.0)
    assert largest_face(faces, scale=2.0, scale_y=1.0) == (20.0, 10.0, 60.0, 30.0)
    assert largest_face(None) is None

    assert angle_difference((1.0, 2.0), (1.5, 0.5)) == 1.5
    assert percentile([3, 1, 2, 4], 0.5) == 3

    reuse = FaceSearch(detector=lambda frame: [(np.array([0, 0, 4, 4]), None, 0.9)], method="reuse")
    frame = np.zeros((8, 8, 3), dtype=np.uint8)
    for _ in range(REUSE_EVERY * 2):
        reuse.find(frame)
    assert reuse.full_searches == 2
    print("selftest ok")


def parse_args():
    """Command line: VIDEO [--device] [--frames], or --test."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    parser.add_argument("--frames", type=int, default=0, help="frames to use after warm-up; 0 = whole video")
    parser.add_argument("--gaze-out", type=Path, help="folder for one gaze CSV per method (pilot.html recordings)")
    parser.add_argument("--test", action="store_true", help="run the self-check and exit")
    return parser.parse_args()


def main():
    """Run the comparison on one video, or the self-check."""
    args = parse_args()
    if args.test:
        selftest()
        return
    if args.video is None:
        sys.exit("give a video or --test")
    searches, search_seconds, gaze_seconds, angles, times_ms = run(args.video, args.device, args.frames)
    if args.gaze_out:
        write_gaze_csvs(args.video, args.gaze_out, angles, times_ms)
    report(args.video, args.device, searches, search_seconds, gaze_seconds, angles)


if __name__ == "__main__":
    main()
