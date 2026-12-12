"""Replay DEC-115 with four known targets per pose. Exploratory, not a live tracker."""

import argparse
from pathlib import Path

import compare
import numpy as np


def self_test():
    """Recover a rotated, shifted screen and reject a degenerate calibration."""
    angles = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1], [0, 0]], dtype=float)
    targets = angles @ np.array([[30, 2], [-3, 25]]) + 50
    mapping = affine(angles[:4], targets[:4])
    np.testing.assert_allclose(mapping(angles, None), targets)
    assert affine(angles[:4] * 0, targets[:4]) is None
    assert strict_cell(-1, 25) is None
    assert strict_cell(75, 50) == 5
    events = [{"use_from_ms": 50, "offset_ms": 250}, {"use_from_ms": 250, "offset_ms": 300}]
    found = [{"start_ms": 0, "dur_ms": 100}, {"start_ms": 100, "dur_ms": 200}]
    means = target_means(events, found, np.array([[0, 3], [3, 6]]))
    np.testing.assert_allclose(means[0], [2, 5])
    assert np.isnan(means[1]).all()


def affine(angles, targets):
    """Fit screen percentages to yaw and pitch, with one vote per known target."""
    design = np.column_stack((angles, np.ones(len(angles))))
    weights, _, rank, _ = np.linalg.lstsq(design, targets, rcond=None)
    if rank < 3:
        return None

    def predict(new_angles, _eyes):
        """Use the same interface as compare.fit_methods."""
        return new_angles @ weights[:2] + weights[2]

    return predict


def strict_cell(x, y):
    """Reject off-screen estimates before assigning a cell."""
    if 0 <= x <= 100 and 0 <= y <= 100:
        return compare.accuracy.cell(x / 100, y / 100)
    return None


def target_means(events, found, values):
    """Average fixation values by duration within each DEC-84 target window."""
    midpoints = np.array([fix["start_ms"] + fix["dur_ms"] / 2 for fix in found])
    durations = np.array([fix["dur_ms"] for fix in found])
    means = np.full((len(events), 2), np.nan)
    for index, event in enumerate(events):
        inside = (event["use_from_ms"] <= midpoints) & (midpoints < event["offset_ms"])
        if inside.any():
            means[index] = np.average(values[inside], axis=0, weights=durations[inside])
    return means


def report(label, estimates, targets):
    """Count all targets, including missing estimates, and report errors for available pairs."""
    valid = np.isfinite(estimates).all(axis=1)
    hits = 0
    outside = 0
    for point, target in zip(estimates[valid], targets[valid], strict=True):
        cell = strict_cell(*point)
        outside += int(cell is None)
        hits += int(cell == strict_cell(*target))
    errors = abs(estimates[valid] - targets[valid])
    median = np.median(errors, axis=0) if valid.any() else [np.nan, np.nan]
    print(f"{label}: {hits}/{len(targets)}, outside={outside}, missing={sum(~valid)}, median %={np.round(median, 2)}")


def replay(events, found, angles, eyes, methods, corners):
    """Hold out twelve targets per pose. Corners may occur later than the scored points."""
    targets = np.array([[event["fx"], event["fy"]] for event in events]) * 100
    rounds = np.array([event["round"] for event in events])
    means = target_means(events, found, angles)
    predictions = {name: target_means(events, found, methods[name](angles, eyes)) for name in ("A", "C")}
    if not corners:
        moving = (rounds >= 2) & (rounds <= 5)
        for name, points in predictions.items():
            report(f"all moving {name}", points[moving], targets[moving])
    local = np.full_like(means, np.nan)
    test = np.zeros(len(events), dtype=bool)
    for pose in range(2, 6):
        indices = np.flatnonzero(rounds == pose)
        anchors = indices[:4]
        if corners:
            anchors = indices[(abs(targets[indices] - 50) > 40).all(axis=1)]
        if len(indices) != 16 or len(anchors) != 4:
            raise ValueError("Expected DEC-115 rounds with 16 targets and four anchors")
        held = np.setdiff1d(indices, anchors)
        test[held] = True
        if np.isfinite(means[anchors]).all():
            mapping = affine(means[anchors], targets[anchors])
            if mapping is not None:
                local[held] = mapping(means[held], None)
        report(f"pose {pose} affine", local[held], targets[held])
    predictions["affine"] = local
    for name, points in predictions.items():
        report(name, points[test], targets[test])


def main():
    """Read existing gaze and head CSVs without processing video again."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, nargs="?")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.video:
        parser.error("Provide the DEC-115 pilot video path")
    events = compare.dec39.load_meta(args.video)["events"]
    frames = compare.read_frames(args.video)
    gaze_rows = compare.fx_mod.read_gaze_csv(args.video.with_name(args.video.stem + "-gaze.csv"))
    found = [fix for fix in compare.fx_mod.fixations(gaze_rows) if compare.has_usable_frame(frames, fix)]
    angles, eyes = compare.fixation_means(frames, found)
    methods, _ = compare.fit_methods(frames, events)
    evaluation = [event for event in events if event["set"] == "eval"]
    for corners in (False, True):
        print("Four corners" if corners else "First four")
        replay(evaluation, found, angles, eyes, methods, corners)


if __name__ == "__main__":
    main()
