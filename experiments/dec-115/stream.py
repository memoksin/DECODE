"""Measure sequential webcam replay, retaining per-frame features for DEC-115."""

import argparse
import csv
import sys
import time
from pathlib import Path

import compare
import head
import numpy as np
import online
import transfer

sys.path.insert(0, str(head.HERE.parent / "dec-62"))
import face_search
import timing


def self_test():
    """Verify crop clipping, eye coordinates and both latency measures."""
    points = np.zeros((478, 2))
    points[[33, 133, 468, 159, 145]] = [[10, 20], [50, 20], [30, 24], [30, 16], [30, 24]]
    assert np.allclose(eye_features(points, (33, 133, 468, 159, 145)), [0, 0.1, 0.2])
    assert eye_features(points, (0, 1, 2, 3, 4)) == [0, 0, 0]
    assert crop(points, 50, 24) == (0, 0, 50, 24)
    assert backlog([40, 20, 10])[-1] == 10


def eye_features(points, indices):
    """Project iris and eyelid separation into the local eye axes, in eye widths."""
    outer, inner, iris, top, bottom = points[list(indices)]
    axis = inner - outer
    width_squared = axis @ axis
    if width_squared < 1:
        return [0, 0, 0]
    normal = np.array([-axis[1], axis[0]])
    offset = iris - (outer + inner) / 2
    return [offset @ axis / width_squared, offset @ normal / width_squared, (bottom - top) @ normal / width_squared]


def crop(points, width, height):
    """Approximate the face detector box from the visible face mesh."""
    left, top = points.min(axis=0)
    right, bottom = points.max(axis=0)
    return max(0, int(left)), max(0, int(top)), min(width, int(right)), min(height, int(bottom))


def backlog(times):
    """Simulate finish minus arrival in ms for one FIFO worker at 30 Hz."""
    delays = []
    delay = 0
    for duration in times:
        delay = max(0, delay - 1000 / 30) + duration
        delays.append(delay)
    return delays


def mesh_features(landmarker, frame):
    """Return one face crop, inferred geometry and independent eye observations."""
    import cv2
    import mediapipe as mp

    height, width = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.face_landmarks:
        return None, []
    points = np.array([[mark.x * width, mark.y * height] for mark in result.face_landmarks[0]])
    box = crop(points, width, height)
    if box[2] <= box[0] or box[3] <= box[1]:
        return None, []
    for indices in (head.LEFT_IRIS, head.RIGHT_IRIS):
        diameter = head.iris_diameter_px(points[list(indices)])
        if not np.isfinite(diameter) or diameter < 1:
            return None, []
    matrix = result.facial_transformation_matrixes[0]
    geometry = head.row_values(points, matrix, head.focal_length_px(width, 68), width, height)
    left = eye_features(points, (33, 133, 468, 159, 145))
    right = eye_features(points, (362, 263, 473, 386, 374))
    return box, [*geometry, *left, *right]


def replay(video, pipe, landmarker, limit, method, weights=None):
    """Time decode through the causal AOI estimate and pose flag. Exclude file writing and model startup."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    search = face_search.FaceSearch(pipe.detector, "reuse-10")
    events = compare.dec39.load_meta(video)["events"]
    initial = [event for event in events if event["set"] == "calib" and event["round"] == 1]
    tracker = online.Adaptive(events if weights is None else initial)
    personal = transfer.Personal(initial, weights) if weights is not None else None
    rows = []
    try:
        while not limit or len(rows) < limit:
            start = time.perf_counter()
            ok, frame = capture.read()
            if not ok:
                break
            stamp = capture.get(cv2.CAP_PROP_POS_MSEC)
            if not rows:
                first = stamp
            if method == "reuse":
                box, features = search.find(frame), []
            else:
                box, features = mesh_features(landmarker, frame)
            detected = time.perf_counter()
            pitch, yaw = face_search.gaze_from_box(pipe, frame, box) if box else ("", "")
            eye = (np.array(features[:3]) + features[3:6]) / 2 if features else None
            position, changed = tracker.update(round(stamp - first, 1), yaw, pitch, eye)
            if personal is not None:
                row = np.array([stamp - first, yaw, pitch, 0, 0, *features]) if features else None
                position = personal.update(round(stamp - first, 1), row, changed, position)
            end = time.perf_counter()
            features = (features or [""] * 15) + list(position or ("", "", "")) + [int(changed)]
            rows.append(
                [round(stamp - first, 1), yaw, pitch, (end - start) * 1000, (detected - start) * 1000, *features]
            )
    finally:
        capture.release()
    if len(rows) <= 10:
        raise ValueError(f"Too few frames in {video}")
    return rows


def save(video, rows, method):
    """Save local features and print warm timing and detection coverage."""
    directory = head.HERE / "rec"
    directory.mkdir(exist_ok=True)
    columns = [
        "t_ms",
        "yaw",
        "pitch",
        "ms",
        "front_ms",
        *head.COLUMNS[2:],
        "lu",
        "lv",
        "lopen",
        "ru",
        "rv",
        "ropen",
        "x_pct",
        "y_pct",
        "cell",
        "pose_changed",
    ]
    with (directory / f"{video.stem}-{method}-{len(rows)}.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(columns)
        for row in rows:
            writer.writerow(row + [""] * (len(columns) - len(row)))
    times = np.array([row[3] for row in rows[10:]])
    front = np.mean([row[4] for row in rows[10:]])
    print(
        video.stem,
        method,
        len(rows),
        "missing",
        sum(row[1] == "" for row in rows),
        "front/mean/p95/late%/fifo95/max",
        np.round(
            [
                front,
                times.mean(),
                np.percentile(times, 95),
                100 * np.mean(times > 1000 / 30),
                np.percentile(backlog(times), 95),
                max(times),
            ],
            2,
        ),
        flush=True,
    )


def main():
    """Run on the DEC-45 environment and local pilot recordings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", nargs="*", type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--train", nargs="+", type=Path, help="Other mesh pilot sessions for the pose switch")
    parser.add_argument("--frames", type=int, default=0)
    parser.add_argument("--method", choices=["mesh", "reuse"], default="mesh")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide pilot videos")

    weights = None
    if args.train:
        names = {video.stem for video in args.train}
        if args.method != "mesh" or len(names) != len(args.train) or any(v.stem in names for v in args.videos):
            parser.error("Use separate mesh training and replay sessions")
        weights = transfer.fit_sessions([transfer.session(video) for video in args.train], slice(None))
    import torch
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    pipe = timing.load_pipeline("mps")
    import run as dec45

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(dec45.FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )
    with vision.FaceLandmarker.create_from_options(options) as landmarker, torch.inference_mode():
        for video in args.videos:
            save(
                video,
                replay(video, pipe, landmarker, args.frames, args.method, weights),
                "personal" if args.train else args.method,
            )


if __name__ == "__main__":
    main()
