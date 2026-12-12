"""Replay a completed DEC-115 anchors stream with a post-hoc head rotation guard."""

import argparse
from pathlib import Path

import compare
import evaluate
import numpy as np
import online


def self_test():
    """Require past calibration only, strict angle bounds and fallback on missing pose."""
    reference = np.array([1.0, 0.0, 0.0])
    rotations = np.array([[1, 3, 0], [1, 3.1, 0], [np.nan, 0, 0], [1, 2, 2]])
    np.testing.assert_array_equal(accept(rotations, reference, 3), [True, False, False, True])


def accept(rotations, reference, threshold):
    """Use Euclidean distance in local yaw/pitch/roll coordinates, in degrees."""
    return np.linalg.norm(rotations - reference, axis=1) <= threshold


def replay(data, events):
    """Reconstruct both controls from raw outputs and verify the saved online trace."""
    initial = [event for event in events if event["set"] == "calib"]
    control = online.Adaptive(initial)
    local = online.Adaptive(events)
    outputs = np.full((len(data), 2, 2), np.nan)
    for index, row in enumerate(data):
        eye = (row[5:8] + row[8:11]) / 2
        angles = row[1:3] if np.isfinite(row[1:3]).all() else ("", "")
        for variant, tracker in enumerate((control, local)):
            point, flag = tracker.update(row[0], *angles, eye)
            if point is not None:
                outputs[index, variant] = point[:2]
        if flag != row[-1]:
            raise ValueError("Pose flags differ from recorded stream")
    np.testing.assert_allclose(outputs[:, 1], data[:, 20:22], equal_nan=True)
    return outputs


def window(times, event):
    """Select samples after the target settling delay."""
    return (times >= event["use_from_ms"]) & (times < event["offset_ms"])


def select(data, outputs, events, threshold):
    """Use the last four completed anchors until a new calibration begins."""
    selected = outputs[:, 0].copy()
    for pose in range(2, 6):
        group = [event for event in events if event["round"] == pose]
        evaluate.verify_order(group)
        if len(group) != 20 or group[3]["offset_ms"] > group[4]["use_from_ms"]:
            raise ValueError("Expected 16 independent targets after calibration")
        known = [np.nanmedian(data[window(data[:, 0], event), 11:14], axis=0) for event in group[:4]]
        reference = np.median(known, axis=0)
        after = data[:, 0] >= group[3]["offset_ms"]
        use_local = after & accept(data[:, 11:14], reference, threshold)
        selected[after] = outputs[after, 0]
        selected[use_local] = outputs[use_local, 1]
    return selected


def self_test_switch():
    """Verify that the fourth anchor must finish before the local output is used."""
    events = []
    for pose in range(2, 6):
        for index in range(20):
            start = len(events) * 10
            events.append(
                {
                    "round": pose,
                    "set": "anchor" if index < 4 else "eval",
                    "fx": index / 20,
                    "fy": 0.5,
                    "use_from_ms": start,
                    "offset_ms": start + 10,
                }
            )
    data = np.zeros((80, 14))
    data[:, 0] = np.arange(80) * 10
    data[5, 11] = 5
    outputs = np.zeros((80, 2, 2))
    outputs[:, 1] = 1
    selected = select(data, outputs, events, 3)
    np.testing.assert_array_equal(selected[:6, 0], [0, 0, 0, 0, 1, 0])


def main():
    """Run after stream.py with the matching pilot video and local stream CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, nargs="?")
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
        return self_test_switch()
    if not args.video or not args.csv or not args.csv.name.startswith(args.video.stem + "-mesh-"):
        parser.error("Provide matching pilot video and mesh CSV")
    meta = compare.dec39.load_meta(args.video)
    data = np.genfromtxt(args.csv, delimiter=",", skip_header=1)
    if meta.get("mode") != "anchors" or meta.get("aborted") or data[-1, 0] < meta["duration_ms"] - 100:
        parser.error("Expected a complete four-anchor pilot")
    events = meta["events"]
    outputs = replay(data, events)
    group = [event for event in events if event["set"] == "eval" and event["round"] > 1]
    for threshold in (2, 3, 4, 5):
        points = select(data, outputs, events, threshold)
        evaluate.score_group(f"guard {threshold}", group, data[:, 0], points, data[:, -1])


if __name__ == "__main__":
    main()
