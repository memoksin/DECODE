"""Measure face crop sensitivity on five matched samples per pilot target."""

import argparse
import csv
from pathlib import Path

import anchors
import compare
import evaluate
import numpy as np
import stream


def self_test():
    """Check asymmetric padding, clipping and deterministic sampling."""
    samples = np.array([[10, 10], [50, 50], [np.nan, 10], [-1, 10]])
    assert count_hits(samples, np.full((4, 2), 10)) == 1
    assert mirror_average((4, 8), (6, -6)) == (5, 7)
    assert forehead((10, 20, 110, 120)) == (10, 10, 110, 120)
    assert forehead((10, 5, 110, 105)) == (10, 0, 110, 105)
    events = [{"use_from_ms": 0, "offset_ms": 1500}]
    assert np.array_equal(sample_indices(np.arange(1500), events), [150, 450, 750, 1050, 1350])


def forehead(box):
    """Add 10% above the original face."""
    left, top, right, bottom = box
    return left, max(0, top - round(0.1 * (bottom - top))), right, bottom


def sample_indices(times, events):
    """Choose nearest frame at each fifth-window midpoint."""
    indices = []
    for event in events:
        start = event["use_from_ms"]
        duration = event["offset_ms"] - start
        for index in range(5):
            stamp = start + (index + 0.5) * duration / 5
            closest = int(np.argmin(abs(times - stamp)))
            if abs(times[closest] - stamp) > 60:
                raise ValueError("Missing pilot window")
            indices.append(closest)
    return np.array(indices)


def mirror_average(raw, flipped):
    """Undo reflection on the horizontal angle (second in the stored CSV)."""
    return (raw[0] + flipped[0]) / 2, (raw[1] - flipped[1]) / 2


def measure(frame, pipe, landmarker, mirror=False):
    """Compare crop variants or a reflected pair and recover iris diameter from depth."""
    box, features = stream.mesh_features(landmarker, frame)
    if box is None:
        return [np.nan] * (6 if mirror else 8)
    height, width = frame.shape[:2]
    focal = stream.head.focal_length_px(width, 68)
    diameter = focal * stream.head.IRIS_DIAMETER_CM * (1 / features[2] + 1 / features[5]) / 2
    values = [box[2] - box[0], diameter]
    if mirror:
        left, top, right, bottom = box
        face = frame[top:bottom, left:right]
        region = (0, 0, right - left, bottom - top)
        raw = stream.face_search.gaze_from_box(pipe, face, region)[::-1]
        flipped = stream.face_search.gaze_from_box(pipe, face[:, ::-1].copy(), region)[::-1]
        return [*values, *raw, *mirror_average(raw, flipped)]
    for region in (box, forehead(box), stream.face_search.grow_box(box, 0.1, width, height)):
        pitch, yaw = stream.face_search.gaze_from_box(pipe, frame, region)
        values.extend([yaw, pitch])
    return values


def source_trace(video):
    """Personal traces retain the same first twenty mesh columns."""
    directory = stream.head.HERE / "rec"
    matches = list(directory.glob(f"{video.stem}-mesh-*.csv")) or list(directory.glob(f"{video.stem}-personal-*.csv"))
    if not matches:
        raise FileNotFoundError(video.stem)
    return max(matches, key=lambda path: int(path.stem.split("-")[-1]))


def run_video(video, pipe, landmarker, mirror=False):
    """Replay only the selected frames from a previously processed recording."""
    import cv2

    directory = stream.head.HERE / "rec"
    source = source_trace(video)
    times = np.loadtxt(source, delimiter=",", skiprows=1, usecols=0)
    events = compare.dec39.load_meta(video)["events"]
    indices = sample_indices(times, events)
    capture = cv2.VideoCapture(str(video))
    rows = []
    try:
        for index in range(len(times)):
            if not capture.grab():
                raise ValueError("Unexpected end of recording")
            if index == 0:
                first_stamp = capture.get(cv2.CAP_PROP_POS_MSEC)
            if index != indices[len(rows)]:
                continue
            ok, frame = capture.retrieve()
            if not ok or abs(capture.get(cv2.CAP_PROP_POS_MSEC) - times[index] - first_stamp) > 50:
                raise ValueError("Frame alignment failed")
            rows.append([times[index], *measure(frame, pipe, landmarker, mirror)])
            if len(rows) == len(indices):
                break
    finally:
        capture.release()
    if len(rows) != len(indices):
        raise ValueError("Incomplete samples")
    suffix = "mirror" if mirror else "crops"
    columns = ["mirror_yaw", "mirror_pitch"] if mirror else ["top_yaw", "top_pitch", "pad_yaw", "pad_pitch"]
    with (directory / f"{video.stem}-{suffix}.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["t_ms", "width", "iris", "raw_yaw", "raw_pitch", *columns])
        writer.writerows(rows)
    print(video.stem, len(rows), flush=True)


def count_hits(points, truth):
    """Count correct cells with missing and off-screen estimates treated as misses."""
    return sum(
        anchors.strict_cell(*point) == anchors.strict_cell(*target) for point, target in zip(points, truth, strict=True)
    )


def totals(events, predictions, truth):
    """Separate the first control round from later evaluation rounds."""
    for first in (True, False):
        mask = np.array([event["set"] == "eval" and (event["round"] == 1) == first for event in events])
        hits = {name: count_hits(points[mask], truth[mask]) for name, points in predictions.items()}
        print("first" if first else "later", mask.sum(), hits)


def score(video, mirror=False):
    """Report each crop separately, projecting matched angles through identical eye positions."""
    suffix = "mirror" if mirror else "crops"
    path = stream.head.HERE / "rec" / f"{video.stem}-{suffix}.csv"
    data = np.loadtxt(path, delimiter=",", skiprows=1)
    events = compare.dec39.load_meta(video)["events"]
    trace = np.genfromtxt(source_trace(video), delimiter=",", skip_header=1)
    if trace[-1, 0] < max(event["offset_ms"] for event in events) - 100:
        raise ValueError("Recording stops before the last target")
    frames = {"t_ms": trace[:, 0], "angles": trace[:, 1:3], "eye": (trace[:, 5:8] + trace[:, 8:11]) / 2}
    indices = sample_indices(frames["t_ms"], events)
    np.testing.assert_allclose(data[:, 0], frames["t_ms"][indices])
    np.testing.assert_allclose(data[:, 3:5], frames["angles"][indices], atol=0.001)
    initial = np.array([event["set"] == "calib" and event["round"] == 1 for event in events])
    truth = np.array([[event["fx"], event["fy"]] for event in events]) * 100
    print(video.stem)
    predictions = {}
    variants = [("mirror", 5)] if mirror else [("forehead", 5), ("padded", 7)]
    for name, col in [("original", 3), *variants]:
        rays = evaluate.project(data[:, col : col + 2], frames["eye"][indices])
        values = np.median(rays.reshape(-1, 5, 2), axis=1)
        valid = initial & np.isfinite(values).all(1)
        if valid.sum() != 9:
            raise ValueError("Incomplete initial calibration")
        mapping = anchors.affine(values[valid], truth[valid])
        if mapping is None:
            raise ValueError("Singular crop calibration")
        predictions[name] = mapping(values, None)
    if mirror:
        totals(events, predictions, truth)
    for pose in sorted({event["round"] for event in events}):
        mask = np.array([event["round"] == pose and event["set"] == "eval" for event in events])
        sizes = data[:, 1:3].reshape(-1, 5, 2)[mask]
        print("pose", pose, "face width / iris diameter px", np.nanmedian(sizes, axis=(0, 1)).round(1))
        for name, points in predictions.items():
            anchors.report(name, points[mask], truth[mask])
            if mirror:
                print("signed xy", np.nanmedian(points[mask] - truth[mask], axis=0).round(2))


def main():
    """Run with the same MPS models as stream.py."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--mirror", action="store_true")
    parser.add_argument("--score-only", action="store_true")
    parser.add_argument("videos", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide pilot recordings")
    if args.score_only:
        for video in args.videos:
            score(video, args.mirror)
        return
    import torch
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    pipe = stream.timing.load_pipeline("mps")
    import run as dec45

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(dec45.FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )
    with vision.FaceLandmarker.create_from_options(options) as landmarker, torch.inference_mode():
        for video in args.videos:
            run_video(video, pipe, landmarker, args.mirror)
            score(video, args.mirror)


if __name__ == "__main__":
    main()
