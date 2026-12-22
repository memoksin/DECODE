"""Measure screen jitter separately from absolute target error and short return survival."""

import argparse
from pathlib import Path

import anchors
import compare
import depth
import drift
import numpy as np
import offline
import paired
import yaw


def self_test():
    """Preserve a four-frame excursion, strict edges, tracking breaks and missing time."""
    times = np.arange(30) * 1000 / 30
    angles = np.zeros((30, 2))
    angles[10:14, 0] = 6
    points = 50 + angles * 5
    np.testing.assert_allclose(stabilize(times, angles, points)[1], points)
    np.testing.assert_allclose(stabilize(times, angles, points)[2], points)
    pulse = np.zeros((5, 4))
    pulse[2, 2:] = 4
    np.testing.assert_allclose(short_filter(pulse)[:, 0], [0, 1, 2, 1, 0])
    pulse[2, 0] = 4
    np.testing.assert_allclose(short_filter(pulse)[:, 0], [0, 0, 4, 0, 0])
    angles[:] = 0
    points[:10] = -10
    points[10:] = 110
    times[10:] += 100
    np.testing.assert_allclose(stabilize(times, angles, points)[1], points)
    times[10:] -= 100
    points[10] = np.nan
    np.testing.assert_allclose(stabilize(times, angles, points)[1], points)
    assert cells(points).max() == -1
    assert cells(np.array([[0, 0], [100, 100], [50, 50]])).tolist() == [0, 8, 4]
    event = {"fx": 0.5, "fy": 0.5, "use_from_ms": 0, "offset_ms": 1000}
    samples = np.full((30, 2), 50.0)
    samples[15:] = np.nan
    assert np.isclose(metrics(times, samples, [event], (100, 100))[-1], 50)


def cells(points):
    """Vectorize strict full-screen cell assignment with -1 for absent or outside."""
    valid = np.isfinite(points).all(1) & (points >= 0).all(1) & (points <= 100).all(1)
    result = np.full(len(points), -1)
    indices = np.minimum((points[valid] * 3 / 100).astype(int), 2)
    result[valid] = indices[:, 0] + 3 * indices[:, 1]
    return result


def short_filter(filtered):
    """Use a symmetric three-tap filter without crossing large angular steps."""
    padded = np.pad(filtered, ((1, 1), (0, 0)), mode="edge")
    result = filtered[:, 2:].copy()
    for neighbor in (padded[:-2], padded[2:]):
        small = np.abs(neighbor[:, :2] - filtered[:, :2]).sum(axis=1) <= 3
        result[small] += (neighbor[small, 2:] - filtered[small, 2:]) / 4
    return result


def segment(values):
    """Average nearby screen medians only where the corresponding gaze angles agree."""
    padded = np.pad(values, ((2, 2), (0, 0)), constant_values=np.nan)
    filtered = np.nanmedian(np.lib.stride_tricks.sliding_window_view(padded, 5, axis=0), axis=2)
    padded = np.pad(filtered, ((5, 5), (0, 0)), constant_values=np.nan)
    neighbors = np.lib.stride_tricks.sliding_window_view(padded, 11, axis=0)
    spread = np.abs(neighbors[:, :2] - filtered[:, :2, None]).sum(axis=1)
    selected = spread <= 3
    total = np.where(selected[:, None], neighbors[:, 2:], 0).sum(axis=2)
    return filtered[:, 2:], total / selected.sum(axis=1, keepdims=True), short_filter(filtered)


def stabilize(times, angles, points):
    """Avoid smoothing through absent observations or jumps in the recording clock."""
    values = np.column_stack((angles, points))
    valid = np.isfinite(values).all(axis=1)
    cuts = (~valid[:-1]) | (~valid[1:]) | (np.diff(times) > 80)
    median = np.full(points.shape, np.nan)
    pooled = median.copy()
    short = median.copy()
    for indices in np.split(np.arange(len(times)), np.flatnonzero(cuts) + 1):
        if valid[indices[0]]:
            median[indices], pooled[indices], short[indices] = segment(values[indices])
    return median, pooled, short


def metrics(times, points, events, size):
    """Return step median/P95, target error median in pixels and correct time percentage."""
    steps, errors = [], []
    total = correct = 0
    period = np.median(np.diff(times))
    ends = np.minimum(times + period, np.r_[times[1:], np.inf])
    assigned = cells(points)
    for event in events:
        start, end = event["use_from_ms"], event["offset_ms"]
        expected = np.array([event["fx"], event["fy"]]) * 100
        inside = (times >= start) & (times < end)
        active = points[inside]
        changes = np.diff(active, axis=0) * size / 100
        steps.extend(np.linalg.norm(changes[np.diff(times[inside]) <= 80], axis=1))
        errors.extend(np.linalg.norm((active - expected) * size / 100, axis=1))
        duration = np.maximum(0, np.minimum(ends, end) - np.maximum(times, start))
        correct += duration[assigned == anchors.strict_cell(*expected)].sum()
        total += end - start
    return [*np.nanpercentile(steps, [50, 95]), np.nanmedian(errors), 100 * correct / total]


def arms(data, calibration):
    """Apply three display variants independently of any scoring window."""
    raw = offline.coordinates(data, drift.neutral(calibration))
    return raw, *stabilize(data[:, 0], data[:, 1:3], raw)


def return_scores(times, points, triples):
    """Score each response by dominant dwell using actual timestamps and strict cells."""
    ends = np.minimum(times + np.median(np.diff(times)), np.r_[times[1:], np.inf])
    fixes = [
        (start, end, cell if cell >= 0 else None) for start, end, cell in zip(times, ends, cells(points), strict=True)
    ]
    hits = {"near": 0, "far": 0}
    for group in triples:
        hits[group[0]["kind"]] += int(all(offline.measure(event, fixes)[-1] for event in group))
    return [hits["near"], hits["far"]]


def evaluate(trace):
    """Use first calibration for all long trials and block-specific maps for returns."""
    data, initial, events = yaw.load(trace)
    video = trace.resolve().parents[2] / "dec-39" / "rec" / (trace.stem.rsplit("-", 2)[0] + ".webm")
    meta = compare.dec39.load_meta(video)
    size = (meta["screen"]["view_w"], meta["screen"]["view_h"])
    tests = [event for event in events if event["set"] == "eval"]
    scores = np.array([metrics(data[:, 0], points, tests, size) for points in arms(data, initial)])
    print(trace.stem, np.round(scores, 2).tolist())
    blocks = []
    if meta.get("mode") == "depth":
        blocks.append((initial, tests, depth.validate(events)[1]))
    elif meta.get("mode") == "drift":
        blocks = drift.validate(events)
    elif meta.get("mode") == "paired":
        _, second, _, _, triples = paired.validate(events)
        blocks.append((second, tests, triples))
    returns = np.zeros((4, 2), dtype=int)
    for calibration, _, triples in blocks:
        variants = arms(data, calibration)
        results = np.array([return_scores(data[:, 0], points, triples) for points in variants])
        returns += results
        print("returns", results.tolist())
        if meta["mode"] == "paired":
            print("paired recent", np.round([metrics(data[:, 0], p, tests, size) for p in variants], 2))
    return scores, returns


def main():
    """Summarize records without treating frames as independent experiments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one trace per session")
    scores, returns = zip(*(evaluate(trace) for trace in args.traces), strict=True)
    print("mean step, P95, error, correct", np.mean(scores, axis=0))
    print("returns", np.sum(returns, axis=0))


if __name__ == "__main__":
    main()
