"""Audit yaw compensation, calibration cross-talk and AOI time losses on saved traces."""

import argparse
from pathlib import Path

import anchors
import crossed
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Recover reversed camera axes and partition missing and wrong dwell without overlap."""
    grid = np.array([[x, y] for x in (10, 50, 90) for y in (10, 50, 90)], float)
    raw = np.column_stack((grid[:, 1], -grid[:, 0]))
    np.testing.assert_allclose(separate(raw, grid, raw), grid)
    coupled = grid @ np.array([[1, 0.5], [0.2, 1]])
    assert not prefer_separate(coupled, grid)
    target = {"fx": 0.5, "fy": 0.5, "use_from_ms": 50, "offset_ms": 650}
    fixes = [(0, 150, None), (150, 250, 1), (250, 350, 3), (350, 450, 0), (450, 550, 4)]
    np.testing.assert_allclose(partition(target, fixes), [100] * 6)
    np.testing.assert_allclose(partition(target, []), [600, 0, 0, 0, 0, 0])


def separate(raw, labels, values):
    """Fit x and y separately from the legacy vertical-first camera ordering."""
    features = raw[:, ::-1]
    center = features.mean(0)
    difference = features - center
    scale = (difference**2).sum(0)
    if np.any(scale < 1e-10):
        raise ValueError("Degenerate axis")
    slopes = (difference * (labels - labels.mean(0))).sum(0) / scale
    return (values[:, ::-1] - center) * slopes + labels.mean(0)


def affine(raw, labels, values):
    """Use the original two-output calibration as control."""
    mapping = anchors.affine(raw, labels)
    if mapping is None:
        raise ValueError("Singular calibration")
    return mapping(values, None)


def prefer_separate(raw, labels):
    """Compare median held-out Euclidean errors within the initial calibration only."""
    errors = []
    for method in (separate, affine):
        distances = []
        for i in range(len(raw)):
            keep = np.arange(len(raw)) != i
            estimate = method(raw[keep], labels[keep], raw[i : i + 1])
            distances.append(np.linalg.norm(estimate - labels[i]))
        errors.append(np.median(distances))
    return errors[0] + 1e-9 < errors[1]


def partition(event, fixes):
    """Partition a target into no fixation, outside, wrong row, wrong column, both and correct ms."""
    start, end = event["use_from_ms"], event["offset_ms"]
    expected = anchors.strict_cell(100 * event["fx"], 100 * event["fy"])
    durations = np.zeros(6)
    for onset, offset, cell in fixes:
        overlap = min(end, offset) - max(start, onset)
        if overlap <= 0:
            continue
        category = 1
        if cell is not None:
            row = cell // 3 != expected // 3
            column = cell % 3 != expected % 3
            category = {(True, False): 2, (False, True): 3, (True, True): 4, (False, False): 5}[row, column]
        durations[category] += overlap
    durations[0] = end - start - durations.sum()
    if durations[0] < -1e-6:
        raise ValueError("Overlapping fixations")
    return durations


def bounds(data):
    """Reuse the original raw I-DT segmentation across every arm."""
    times = data[:, 0]
    period = np.median(np.diff(times))
    for first, stop in offline.intervals(times, data[:, 1:3], 5):
        end = times[stop - 1] + period
        if stop < len(times):
            end = min(end, times[stop])
        yield first, stop, times[first], end


def score(points, intervals, events):
    """Compute prespecified scores and a disjoint duration breakdown."""
    fixes = []
    for first, stop, start, end in intervals:
        cell = anchors.strict_cell(*np.median(points[first:stop], axis=0))
        fixes.append((start, end, cell))
    rows = [offline.measure(event, fixes) for event in events]
    parts = np.sum([partition(event, fixes) for event in events], axis=0)
    parts = 100 * parts / parts.sum()
    result = crossed.summary(rows)
    np.testing.assert_allclose(parts[-1], result[1], atol=1e-7)
    return np.array(result[1:]), parts


def features(data, initial):
    """Return vertical-first inputs so axis separation matches both camera conventions."""
    return data[:, 1:3], offline.projection(data, initial, "full")[:, ::-1]


def variants(data, initial):
    """Refit both maps and preserve the original pose switch and training labels."""
    times = data[:, 0]
    labels = np.array([[e["fx"], e["fy"]] for e in initial]) * 100
    _, flags = transfer.baseline({"data": data, "initial": initial, "times": times})
    predictions = []
    for values in features(data, initial):
        centers = transfer.medians(times, values, initial)
        if not np.isfinite(centers).all():
            raise ValueError("Missing calibration")
        full = affine(centers, labels, values)
        single = separate(centers, labels, values)
        chosen = prefer_separate(centers, labels)
        predictions.append([full, single, single if chosen else full])
    for name, pair in zip(("full", "separate", "selected"), zip(*predictions, strict=True), strict=True):
        yield name, transfer.switch(flags, *pair)


def angle_endpoints(data, initial, events, endpoints):
    """Replace only the physical intersection calculation with a matched raw angle difference."""
    neutral = [e for e in initial if e["fx"] == e["fy"] == 0.5]
    center = transfer.medians(data[:, 0], data[:, 2], neutral)[0]
    result = []
    for move, (rotation, _) in zip(("turn-right", "turn-left"), endpoints, strict=True):
        group = [e for e in events if e["set"] == "yaw-anchor" and e["move"] == move]
        bias = np.median(transfer.medians(data[:, 0], data[:, 2], group)) - center
        result.append((rotation, bias))
    return result


def compare_yaw(data, initial, events, intervals):
    """Cross two fixed maps with three corrections without changing fixation boundaries."""
    yaw.validate(events)
    physical = yaw.train(data, initial, events, True)
    angular = angle_endpoints(data, initial, events, physical)
    print("angular endpoints", angular)
    tests = [e for e in events if e["set"] == "eval"]
    groups = [[e for e in tests if e["move"] == pose] for pose in ("still", "turn-right", "turn-left")]
    groups.append(groups[1] + groups[2])
    labels = np.array([[e["fx"], e["fy"]] for e in initial]) * 100
    for name, model in (("none", []), ("angular", angular), ("physical", physical)):
        frames = yaw.correct(data, initial, model)
        for kind, values in zip(("angles", "rays"), features(frames, initial), strict=True):
            centers = transfer.medians(data[:, 0], values, initial)
            points = affine(centers, labels, values)
            print(kind, name, [score(points, intervals, group)[0].round(3).tolist() for group in groups])


def audit(trace, results):
    """Measure one session without exposing evaluation coordinates to either model."""
    data, initial, events = yaw.load(trace)
    intervals = list(bounds(data))
    if any(e["set"] == "yaw-anchor" for e in events):
        compare_yaw(data, initial, events, intervals)
    tests = [e for e in events if e["set"] == "eval"]
    moving = max(e["round"] for e in tests) > 2
    predictions = list(variants(data, initial))
    np.testing.assert_allclose(predictions[0][1], offline.coordinates(data, initial), atol=1e-7)
    for moved, label in ((False, "still"), (True, "moved")):
        group = [e for e in tests if (moving and e["move"] != "still") == moved]
        if not group:
            continue
        scores = []
        for name, points in predictions:
            values, parts = score(points, intervals, group)
            scores.append(values)
            if name == "full":
                results[label + "-parts"].append(parts)
        results[label].append(scores)
        print(trace.stem[-15:], label, len(group), np.round(scores, 3).tolist())


def main():
    """Summarize paired results with equal weight per recording."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    stems = {p.stem.rsplit("-", 2)[0] for p in args.traces}
    if not stems or len(stems) != len(args.traces):
        parser.error("Provide one trace per session")
    results = {"still": [], "moved": [], "still-parts": [], "moved-parts": []}
    for trace in args.traces:
        audit(trace, results)
    for group in ("still", "moved"):
        if results[group]:
            scores = np.array(results[group])
            print(group, "mean %, total changes/hits", scores[:, :, 0].mean(0), scores[:, :, 1:].sum(0))
            print("partition", np.mean(results[group + "-parts"], 0))


if __name__ == "__main__":
    main()
