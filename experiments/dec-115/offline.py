"""Measure fixation duration and spurious AOI changes on known pilot targets."""

import argparse
from pathlib import Path

import anchors
import compare
import evaluate
import numpy as np
import transfer


def self_test():
    """Reject gaps, preserve real changes and penalize missing or off-screen time."""
    check_depth()
    times = np.arange(9) * 100
    initial = [{"use_from_ms": stamp, "offset_ms": stamp + 80} for stamp in times]
    depth = np.array([60.0] * 8 + [90.0])
    rays = np.column_stack([depth * 0.1, 10 - depth * 0.2])
    expected = np.tile([6, -2], (9, 1))
    np.testing.assert_allclose(correct_bias(times, rays, depth, initial, 10), expected)
    check_rotation()
    angles = np.zeros((12, 2))
    times = np.arange(12) * 33.3
    times[6:] += 100
    assert list(intervals(times, angles, 5)) == [(0, 6), (6, 12)]
    angles[6] = np.nan
    assert list(intervals(times, angles, 5)) == [(0, 6), (7, 12)]
    event = {"fx": 0.5, "fy": 0.5, "use_from_ms": 100, "offset_ms": 600}
    fixes = [(0, 200, 4), (200, 300, 4), (300, 400, None), (400, 500, 7)]
    assert measure(event, fixes) == (500, 300, 200, 1, 1)
    assert measure(event, []) == (500, 0, 0, 0, 0)
    # A wider median can erase a short return visit even on noise-free input.
    times = np.arange(30) * 1000 / 30
    angles = np.zeros((30, 2))
    angles[10:14, 0] = 6
    assert list(intervals(times, angles, 5)) == [(0, 10), (10, 14), (14, 30)]
    assert list(intervals(times, angles, 9)) == [(0, 30)]
    points = np.full((30, 2), 50)
    points[10:14, 0] = 90
    assert [row[2] for row in fixations(times, angles, points, 5)] == [4, 5, 4]


def check_rotation():
    """Zero yaw must recover bias exactly and a rotated offset changes ray depth."""
    slopes = np.array([[0.2, 0.1], [0.2, 0.1], [0.2, 0.1]])
    offset = np.array([0.1, -0.1])
    rotated = rotate_offset(slopes, offset, np.array([0, 90, -90]))
    np.testing.assert_allclose(rotated[:, 0], [0.3, 0.2 / 0.9, 0.2 / 1.1])
    np.testing.assert_allclose(rotated[:, 1], 0)
    np.testing.assert_allclose(rotate_offset(slopes, np.zeros(2), np.arange(3)), slopes)


def check_depth():
    """Recover doubled distance despite biased iris depth and reject collapsed eyes."""
    data = np.zeros((12, 12))
    data[:, 0] = np.arange(12) * 100
    data[:, 5] = -3
    data[:, 8] = 3
    data[:, [7, 10]] = 60
    data[9:, [5, 8]] *= 0.5
    data[10, 11] = 60
    data[11, 5] = data[11, 8]
    initial = [{"use_from_ms": i * 100, "offset_ms": i * 100 + 80} for i in range(9)]
    eyes = binocular(data, initial)
    np.testing.assert_allclose(eyes[9:, 2], [120, 60, 60])


def intervals(times, angles, window):
    """Run DEC-84 I-DT within contiguous valid segments. Zero denotes trailing five."""
    valid = np.isfinite(angles).all(axis=1)
    cuts = (~valid[:-1]) | (~valid[1:]) | (np.diff(times) > 80)
    for indices in np.split(np.arange(len(times)), np.flatnonzero(cuts) + 1):
        if len(indices) < 2:
            continue
        if window:
            filtered = compare.fx_mod.smooth(angles[indices], window)
        else:
            filtered = transfer.trailing(times[indices], angles[indices])
        for first, last in compare.fx_mod.idt(times[indices], filtered):
            yield indices[first], indices[last] + 1


def measure(event, fixes):
    """Count in-panel switches and correctly assigned time over the full usable window."""
    start, end = event["use_from_ms"], event["offset_ms"]
    expected = anchors.strict_cell(100 * event["fx"], 100 * event["fy"])
    durations = np.zeros(9)
    previous = None
    changes = 0
    for onset, offset, cell in fixes:
        overlap = min(end, offset) - max(start, onset)
        if overlap <= 0 or cell is None:
            continue
        durations[cell] += overlap
        changes += int(previous is not None and previous != cell)
        previous = cell
    hit = int(durations[expected] > np.max(np.delete(durations, expected)))
    return end - start, durations.sum(), durations[expected], changes, hit


def binocular(data, initial):
    """Infer relative depth from normalized iris separation under weak perspective.

    Estimate the physical separation from the nine calibration targets. The cosine
    approximates foreshortening under yaw. Fall back to the original midpoint
    wherever the two iris rays do not provide a usable separation.
    """
    left, right = data[:, 5:8], data[:, 8:11]
    midpoint = (left + right) / 2
    with np.errstate(divide="ignore", invalid="ignore"):
        left_ray = left / left[:, 2:3]
        right_ray = right / right[:, 2:3]
        separation = np.linalg.norm(left_ray[:, :2] - right_ray[:, :2], axis=1)
        cosine = np.cos(np.radians(data[:, 11]))
        valid = (separation > 1e-6) & (cosine > 1e-6) & (left[:, 2] > 0) & (right[:, 2] > 0)
        spacing = np.where(valid, separation * midpoint[:, 2] / cosine, np.nan)
        reference = np.median(transfer.medians(data[:, 0], spacing, initial))
        depth = reference * cosine / separation
    if not np.isfinite(reference):
        return midpoint
    midpoint[valid] = (left_ray[valid] + right_ray[valid]) / 2 * depth[valid, None]
    return midpoint


def rotate_offset(slopes, offset, yaw_delta):
    """Rotate a camera-plane correction around the vertical head axis in degrees."""
    angle = np.radians(yaw_delta)
    # MediaPipe uses z toward the camera. The unit ray starts at z = -1 here.
    denominator = 1 - np.sin(angle) * offset[0]
    shifted = slopes + np.column_stack([np.cos(angle) * offset[0], np.full(len(angle), offset[1])])
    valid = np.isfinite(denominator) & (denominator > 0)
    result = slopes + offset
    result[valid] = shifted[valid] / denominator[valid, None]
    return result


def correct_bias(times, rays, depth, initial, center_y_cm, rotation=None):
    """Cancel the depth-dependent part of a constant gaze slope error.

    The symmetric calibration grid estimates the ray intersection at screen
    center. Keep the intercept for the subsequent affine fit. Only extrapolate
    the change relative to calibration depth.
    """
    center = np.median(transfer.medians(times, rays, initial), axis=0)
    reference = np.median(transfer.medians(times, depth, initial))
    if not np.isfinite(reference) or reference <= 0:
        raise ValueError("Invalid calibration depth")
    slope = (np.array([0, center_y_cm]) - center) / reference
    corrected = rays + (depth - reference)[:, None] * slope
    if rotation is not None:
        eyes, yaw = rotation
        neutral = np.median(transfer.medians(times, yaw, initial))
        with np.errstate(divide="ignore", invalid="ignore"):
            slopes = (rays - eyes[:, :2]) / depth[:, None]
        rotated = rotate_offset(slopes, slope, yaw - neutral)
        corrected += depth[:, None] * (rotated - (slopes + slope))
    return corrected


def projection(data, initial, geometry):
    """Vary the geometric projection independently of the pose switch."""
    times = data[:, 0]
    eyes = (data[:, 5:8] + data[:, 8:11]) / 2
    if geometry == "binocular":
        eyes = binocular(data, initial)
    elif geometry in ("fixed", "xy", "depth"):
        origin = np.median(transfer.medians(times, eyes, initial), axis=0)
        if geometry != "xy":
            eyes[:, :2] = origin[:2]
        if geometry != "depth":
            eyes[:, 2] = origin[2]
    rays = evaluate.project(data[:, 1:3], eyes)
    if geometry in ("bias", "yaw"):
        # Exploratory assumption for this laptop, not measured display geometry.
        rotation = (eyes, data[:, 11]) if geometry == "yaw" else None
        return correct_bias(times, rays, eyes[:, 2], initial, 10.0, rotation)
    return rays


def coordinates(data, initial, geometry="full"):
    """Keep the original pose switch and fit both affine maps on nine labels only."""
    times = data[:, 0]
    _, changed = transfer.baseline({"times": times, "initial": initial, "data": data})
    labels = np.array([[event["fx"], event["fy"]] for event in initial]) * 100
    angles = data[:, 1:3]
    rays = projection(data, initial, geometry)
    predictions = []
    for features in (angles, rays):
        centers = transfer.medians(times, features, initial)
        if not np.isfinite(centers).all():
            raise ValueError("Missing calibration target")
        mapping = anchors.affine(centers, labels)
        if mapping is None:
            raise ValueError("Degenerate calibration")
        predictions.append(mapping(features, None))
    return transfer.switch(changed, *predictions)


def fixations(times, angles, points, window):
    """Use one screen median per fixation and cap its duration at the next sample."""
    period = np.median(np.diff(times))
    fixes = []
    for first, stop in intervals(times, angles, window):
        end = times[stop - 1] + period
        if stop < len(times):
            end = min(end, times[stop])
        cell = anchors.strict_cell(*np.median(points[first:stop], axis=0))
        fixes.append((times[first], end, cell))
    return fixes


def score(trace, geometry="full", by_pose=False):
    """Replay raw DEC-115 features, ignoring all previously estimated screen columns."""
    stem = trace.stem.rsplit("-", 2)[0]
    video = Path(__file__).resolve().parents[1] / "dec-39" / "rec" / (stem + ".webm")
    meta = compare.dec39.load_meta(video)
    initial = [event for event in meta["events"] if event["set"] == "calib" and event["round"] == 1]
    tests = [event for event in meta["events"] if event["set"] == "eval"]
    data = np.genfromtxt(trace, delimiter=",", skip_header=1, usecols=range(12))
    if meta.get("aborted") or len(initial) != 9 or not tests or data[-1, 0] < tests[-1]["offset_ms"] - 100:
        raise ValueError("Incomplete recording")
    if np.any(np.diff(data[:, 0]) <= 0) or initial[-1]["offset_ms"] > tests[0]["onset_ms"]:
        raise ValueError("Check timestamps and calibration order")
    points = coordinates(data, initial, geometry)
    moving = max(event["round"] for event in tests) > 2
    for window in (0, 5, 9):
        fixes = fixations(data[:, 0], data[:, 1:3], points, window)
        for event in tests:
            pose = "moved" if moving and event["round"] > 1 else "still"
            row = measure(event, fixes)
            yield (pose, window), row
            if by_pose and pose == "moved":
                yield (event["move"], window), row


def main():
    """Summarize time fractions and transitions separately for stable and displaced poses."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument(
        "--geometry", choices=["full", "binocular", "fixed", "xy", "depth", "bias", "yaw"], default="full"
    )
    parser.add_argument("--by-pose", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one complete mesh or personal CSV per recording")
    groups = {}
    for trace in args.traces:
        for key, row in score(trace, args.geometry, args.by_pose):
            groups.setdefault(key, []).append(row)
    for key, rows in groups.items():
        total, covered, correct, changes, hits = np.sum(rows, axis=0)
        print(
            key,
            "covered/correct %",
            np.round(100 * np.array([covered, correct]) / total, 2),
            "changes",
            int(changes),
            "hits",
            int(hits),
            "/",
            len(rows),
        )


if __name__ == "__main__":
    main()
