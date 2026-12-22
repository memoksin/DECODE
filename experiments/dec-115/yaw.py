"""Estimate horizontal gaze bias from matched neutral and turned calibration points."""

import argparse
from pathlib import Path

import compare
import crossed
import evaluate
import numpy as np
import offline
import transfer


def self_test():
    """Recover a known bias, preserve initial calibration and saturate each direction independently."""
    samples = np.zeros((8, 12))
    samples[:, 0] = np.arange(8) * 100
    samples[:, [7, 10]] = 60
    samples[:, 11] = [1, -9, -9, 11, 11, -19, 6, 1]
    samples[:, 2] = [0, 3, 3, -4, -4, 3, -2, 0]
    events = [
        {"fx": 0.5, "fy": 0.5, "use_from_ms": i * 100, "offset_ms": i * 100 + 80, "set": "calib" if not i else "anchor"}
        for i in range(5)
    ]
    initial = events[:1]
    right = fit(samples, initial, events[1:3], -1)
    left = fit(samples, initial, events[3:], 1)
    fixed = correct(samples, initial, [right, left])
    np.testing.assert_allclose(fixed[:, 2], 0)
    np.testing.assert_allclose(correct(samples, initial, [right])[6, 2], -2)
    assert samples[1, 2] == 3
    for invalid in [events[3:], [dict(events[1], set="eval")], [dict(events[1], fx=0.1)]]:
        try:
            fit(samples, initial, invalid, -1)
        except ValueError:
            continue
        raise AssertionError("Invalid training data accepted")


def neutral(data, initial):
    """Estimate the reference pose from calibration only."""
    return np.median(transfer.medians(data[:, 0], data[:, 11], initial))


def fit(data, initial, anchors, sign):
    """Return signed head rotation and gaze error at the calibrated endpoint."""
    if not anchors or any(event["set"] not in ("anchor", "yaw-anchor") for event in anchors):
        raise ValueError("Expected dedicated turn calibration")
    if any(event["set"] != "calib" for event in initial):
        raise ValueError("Expected neutral calibration")
    times = data[:, 0]
    eyes = (data[:, 5:8] + data[:, 8:11]) / 2
    rays = evaluate.project(data[:, 1:3], eyes)
    centers = transfer.medians(times, rays[:, 0], initial)
    lookup = {(event["fx"], event["fy"]): x for event, x in zip(initial, centers, strict=True)}
    targets = np.array([lookup.get((event["fx"], event["fy"]), np.nan) for event in anchors])
    x, depth, angle, head = transfer.medians(
        times, np.column_stack((eyes[:, 0], eyes[:, 2], data[:, 2], data[:, 11])), anchors
    ).T
    rotation = head - neutral(data, initial)
    bias = angle - np.degrees(np.arctan2(x - targets, depth))
    if not np.isfinite([rotation, bias, depth]).all() or np.any(depth <= 0) or np.any(sign * rotation < 5):
        raise ValueError("Unmatched, missing or insufficiently turned calibration")
    return np.median(rotation), np.median(bias)


def correct(data, initial, endpoints):
    """Apply a bounded piecewise linear correction after calibration, preserving raw frames."""
    delta = data[:, 11] - neutral(data, initial)
    active = (data[:, 0] >= initial[-1]["offset_ms"]) & np.isfinite(delta)
    fixed = data.copy()
    for rotation, bias in endpoints:
        fixed[active, 2] -= bias * np.clip(delta[active] / rotation, 0, 1)
    return fixed


def load(trace):
    """Read only the raw frame columns and check the neutral block and timeline."""
    stem = trace.stem.rsplit("-", 2)[0]
    meta = compare.dec39.load_meta(Path(__file__).resolve().parents[1] / "dec-39" / "rec" / (stem + ".webm"))
    data = np.genfromtxt(trace, delimiter=",", skip_header=1, usecols=range(12))
    events = meta["events"]
    initial = [e for e in events if e["set"] == "calib" and e["round"] == 1]
    if meta.get("aborted") or len(initial) != 9 or initial != events[:9] or not crossed.ordered(events):
        raise ValueError("Invalid pilot")
    if (
        not np.isfinite(data[:, 0]).all()
        or np.any(np.diff(data[:, 0]) <= 0)
        or data[-1, 0] < events[-1]["offset_ms"] - 100
    ):
        raise ValueError("Incomplete trace")
    return data, initial, events


def train(data, initial, events, bilateral):
    """Use only the designated anchors at the same positions as the neutral grid."""
    turns = [("turn-right", -1)]
    if bilateral:
        turns.append(("turn-left", 1))
    endpoints = []
    kind = "yaw-anchor" if bilateral else "anchor"
    for move, sign in turns:
        anchors = [e for e in events if e["set"] == kind and e["move"] == move]
        if len(anchors) != (2 if bilateral else 4):
            raise ValueError("Missing turn anchors")
        endpoints.append(fit(data, initial, anchors, sign))
    return endpoints


def report(trace, session, endpoints):
    """Keep raw fixation boundaries and compare duration, transitions and hits by pose."""
    data, initial, events = session
    tests = [e for e in events if e["set"] == "eval"]
    groups = {"neutral": [e for e in tests if e["round"] == 1 or e.get("move") == "still"]}
    for move in ("turn-right", "turn-left"):
        groups[move] = [e for e in tests if e.get("direction", e.get("move")) == move]
    if any(e["set"] == "yaw-anchor" for e in events):
        groups["combined"] = groups["turn-left"] + groups["turn-right"]
    print(trace.stem, "coverage %, correct %, changes, hits")
    for frames in (data, correct(data, initial, endpoints)):
        points = offline.coordinates(frames, initial)
        fixes = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
        for label, group in groups.items():
            if group:
                rows = [offline.measure(event, fixes) for event in group]
                print(label, len(rows), np.round(crossed.summary(rows), 5))


def validate(events):
    """Reject missing, reordered or overlapping calibration and evaluation target sets."""
    if len(events) != 40 or not crossed.ordered(events):
        raise ValueError("Incomplete bilateral pilot")
    for event in events[:9]:
        if event["set"] != "calib" or event["move"] != "still":
            raise ValueError("Invalid neutral calibration")
    for event in events[9:13]:
        if event["set"] != "yaw-anchor" or (event["fx"], event["fy"]) != (0.5, 0.5):
            raise ValueError("Expected center calibration before evaluation")
    positions = {(e["fx"], e["fy"]) for e in events[:9]}
    tests = events[13:]
    grid = {(e["fx"], e["fy"]) for e in tests}
    if len(positions) != 9 or positions & grid or {compare.accuracy.cell(x, y) for x, y in grid} != set(range(9)):
        raise ValueError("Invalid or shared test positions")
    for move in ("still", "turn-left", "turn-right"):
        group = [e for e in tests if e["set"] == "eval" and e["move"] == move]
        if len(group) != 9 or {(e["fx"], e["fy"]) for e in group} != grid:
            raise ValueError("Invalid pose targets")


def main():
    """Run a separate source transfer or score one new bilateral pilot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--source", type=Path)
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces:
        parser.error("Provide evaluation traces")
    if args.source:
        endpoints = train(*load(args.source), False)
        print("source rotation, bias", endpoints)
    for trace in args.traces:
        session = load(trace)
        if args.source:
            if trace.stem.rsplit("-", 2)[0] == args.source.stem.rsplit("-", 2)[0]:
                parser.error("Training session cannot be scored")
        else:
            validate(session[2])
            endpoints = train(*session, True)
            print("right and left rotation, bias", endpoints)
        report(trace, session, endpoints)


if __name__ == "__main__":
    main()
