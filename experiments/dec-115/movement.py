"""Detect relative screen movements without using probe timestamps or axes."""

import argparse
from pathlib import Path

import anchors
import depth
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Recover a brief two-step movement and reject missing frames and duplicate peaks."""
    times = np.arange(90) * 1000 / 30
    points = np.zeros((90, 2))
    points[33:57, 0] = 15
    initial = [{"use_from_ms": 0, "offset_ms": 800}]
    group = [
        {"onset_ms": start, "use_from_ms": start + 500, "offset_ms": end, "fx": x, "fy": 0.5}
        for start, end, x in [(0, 900, 0.3), (900, 1700, 0.45), (1700, 3000, 0.3)]
    ]
    peaks, threshold = detect(times, points, initial)
    assert threshold == 0 and len(peaks) == 2
    assert resolved(group, peaks)
    assert not resolved(group, peaks[:1])
    assert not resolved(group, peaks + [(750, 1)])
    assert not resolved(group, [(1100, 2), (1900, -2)])
    assert not resolved(group, [(1100, 1), (1199, 1), (1900, -1)])
    stable = [{"use_from_ms": 0, "offset_ms": 800}]
    assert separable(times, points, stable, [group]) == (0, 1)
    assert separable(times, points, [{"use_from_ms": 0, "offset_ms": 3000}], [group]) == (15, 0)
    shifted = times.copy()
    shifted[33:] += 100
    assert len(detect(shifted, points, initial)[0]) == 1
    points[33] = np.nan
    assert len(detect(times, points, initial)[0]) == 1


def direction(delta):
    """Encode horizontal as ±1 and vertical as ±2, with zero for no displacement."""
    axis = np.argmax(abs(delta))
    return int(np.sign(delta[axis]) * (axis + 1))


def differences(times, points, initial):
    """Return changes and the maximum within the specified stationary windows."""
    windows = np.lib.stride_tricks.sliding_window_view(points, 12, axis=0)
    stamps = np.lib.stride_tricks.sliding_window_view(times, 12)
    valid = np.isfinite(windows).all(axis=(1, 2)) & (np.diff(stamps, axis=1).max(1) <= 80)
    calibration = np.zeros(len(stamps), dtype=bool)
    for event in initial:
        calibration |= (stamps[:, 0] >= event["use_from_ms"]) & (stamps[:, -1] < event["offset_ms"])
    if not np.any(calibration & valid):
        raise ValueError("No complete calibration windows")
    delta = np.median(windows[:, :, 6:], axis=2) - np.median(windows[:, :, :6], axis=2)
    strength = abs(delta).max(1)
    threshold = strength[calibration & valid].max()
    centers = stamps[:, 6]
    return centers, delta, strength, valid, threshold


def detect(times, points, initial):
    """Use only the original calibration targets to set the detection threshold."""
    centers, delta, strength, valid, threshold = differences(times, points, initial)
    active = valid & (strength > threshold)
    peaks = []
    for index in np.argsort(-strength, kind="stable"):
        if active[index]:
            peaks.append((centers[index], direction(delta[index])))
            active[abs(centers - centers[index]) <= 200] = False
    return sorted(peaks), threshold


def extra(events, peaks):
    """Count peaks during the scored part of stationary target displays."""
    return sum(event["use_from_ms"] <= stamp < event["offset_ms"] for event in events for stamp, _ in peaks)


def expected(group):
    """Read movement directions from labels for scoring only."""
    targets = np.array([[event["fx"], event["fy"]] for event in group])
    return [direction(step) for step in np.diff(targets, axis=0)]


def resolved(group, peaks):
    """Require one correctly signed peak per response and none during stable windows."""
    if extra(group, peaks):
        return False
    for event, sign in zip(group[1:], expected(group), strict=True):
        hits = [value for stamp, value in peaks if event["onset_ms"] <= stamp < event["use_from_ms"]]
        if hits != [sign]:
            return False
    return True


def report(times, points, triples, peaks):
    """Distinguish failures of windowed localization from missed or spurious peaks."""
    for kind in ("near", "far"):
        for group in triples:
            if group[0]["kind"] != kind:
                continue
            centers = transfer.medians(times, points, group)
            known = [direction(step) for step in np.diff(centers, axis=0)]
            start, end = group[0]["use_from_ms"], group[-1]["offset_ms"]
            observed = [(round(stamp - start), sign) for stamp, sign in peaks if start <= stamp < end]
            print(kind, expected(group), "known", known, "peaks", observed, "resolved", resolved(group, peaks))


def separable(times, points, stable, triples):
    """Diagnose response peaks against held-out stationary noise, never for inference."""
    centers, delta, strength, valid, floor = differences(times, points, stable)
    indices = np.flatnonzero(valid & (strength > floor))
    peaks = [(centers[index], direction(delta[index])) for index in indices]
    successes = 0
    for group in triples:
        steps = []
        for event, sign in zip(group[1:], expected(group), strict=True):
            steps.append(
                any(event["onset_ms"] <= stamp < event["use_from_ms"] and value == sign for stamp, value in peaks)
            )
        successes += int(all(steps))
    return floor, successes


def iris_coordinates(trace, times, initial):
    """Fit the average eye-local iris offsets using neutral calibration only."""
    eyes = np.genfromtxt(trace, delimiter=",", skip_header=1, usecols=(14, 15, 17, 18))
    offsets = (eyes[:, :2] + eyes[:, 2:]) / 2
    labels = np.array([[event["fx"], event["fy"]] for event in initial]) * 100
    mapping = anchors.affine(transfer.medians(times, offsets, initial), labels)
    if mapping is None:
        raise ValueError("Degenerate iris calibration")
    return mapping(offsets, None)


def diagnose(trace, times, points, initial, stable, triples):
    """Compare the two-eye average and full model on identical return windows."""
    probes = []
    for group in triples:
        probes.extend(group)
    for name, estimates in (("full", points), ("iris", iris_coordinates(trace, times, initial))):
        for kind in ("near", "far"):
            subset = [group for group in triples if group[0]["kind"] == kind]
            print(name, kind, "noise %, separable", separable(times, estimates, stable, subset))
        for events in (stable, probes):
            targets = np.array([[event["fx"], event["fy"]] for event in events]) * 100
            errors = transfer.medians(times, estimates, events) - targets
            print(name, len(events), "median absolute %", np.median(abs(errors), axis=0))


def evaluate(trace):
    """Score only after blind detection, using the original nine-point full map."""
    data, initial, events = yaw.load(trace)
    times = data[:, 0]
    points = offline.coordinates(data, initial)
    peaks, threshold = detect(times, points, initial)
    tests = [event for event in events if event["set"] == "eval"]
    count = extra(tests, peaks)
    minutes = sum(event["offset_ms"] - event["use_from_ms"] for event in tests) / 60000
    print(trace.stem, "threshold %, extra, minutes", round(threshold, 3), count, round(minutes, 4))
    if any(event["set"] == "return" for event in events):
        blocks, triples = depth.validate(events)
        diagnose(trace, times, points, initial, blocks[60], triples)
        report(times, points, triples, peaks)
    return count, minutes


def main():
    """Aggregate stable-window events per recorded target minute."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one trace per session")
    count, minutes = np.sum([evaluate(trace) for trace in args.traces], axis=0)
    print("extra, minutes, rate", count, minutes, count / minutes)


if __name__ == "__main__":
    main()
