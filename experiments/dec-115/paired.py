"""Test two consecutive nine-point calibrations with early and late long targets."""

import argparse
from pathlib import Path

import crossed
import drift
import grouping
import numpy as np
import offline
import yaw


def self_test():
    """Reject lost visits, late decay and pooled gains below the preset boundary."""
    control = np.array([50, 50, 50, 1, 10, 5, 1, 2])
    gain = np.array([-1, 7, 3, 2, 0, 0, 0, 0])
    assert passes(control, control + gain)
    for index in (0, 2, 4, 5, 6, 7):
        change = gain.copy()
        change[index] -= 1
        assert not passes(control, control + change)
    assert not passes(control, control + gain + [0, 0, 0, 1, 0, 0, 0, 0])
    assert not passes(control, control + [7, -2, 3, 0, 0, 0, 0, 0])
    control[6] = 0
    assert not passes(control, control + gain)


def passes(control, recent):
    """Apply the registered criteria before rounding."""
    early, late, pooled, changes, hits, pairs, near, far = recent - control
    return bool(
        min(early, late) >= -1
        and pooled >= 3
        and changes <= 2
        and min(hits, pairs, near, far) >= 0
        and min(recent[-2:]) >= 1
    )


def validate(events):
    """Separate the two maps from every test label and verify repeated positions."""
    if len(events) != 72 or not crossed.ordered(events):
        raise ValueError("Incomplete paired trial")
    first, second = events[:9], events[9:18]
    early, late = events[18:27], events[63:]
    triples = [events[index : index + 3] for index in range(27, 63, 3)]
    drift.check_probes(events, triples)
    if any(event["set"] != "calib" for event in events[:18]):
        raise ValueError("Expected two consecutive calibrations")
    if any(event["set"] != "eval" for event in early + late):
        raise ValueError("Expected two long test blocks")
    if [event["round"] for event in events] != [1] * 9 + [2] * 54 + [3] * 9:
        raise ValueError("Unexpected round order")
    if drift.positions(first) != drift.positions(second)[::-1]:
        raise ValueError("Expected reverse order")
    if len(set(drift.positions(first + early))) != 18 or sorted(drift.positions(early)) != sorted(
        drift.positions(late)
    ):
        raise ValueError("Calibration overlap or unmatched tests")
    return first, second, early, late, triples


def score(data, points, early, late, triples):
    """Report separate and duration-weighted dwell with no pairs across the probe block."""
    fixes = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
    tests = early + late
    rows = [offline.measure(event, fixes) for event in tests]
    for group in (rows[:9], rows[9:]):
        print("coverage %, dwell %, changes, hits", np.round(crossed.summary(group), 4))
    pairs, _ = grouping.pair_counts(tests, rows)
    returns = {"near": 0, "far": 0}
    for triple in triples:
        returns[triple[0]["kind"]] += int(all(offline.measure(event, fixes)[-1] for event in triple))
    result = np.array(
        [
            crossed.summary(rows[:9])[1],
            crossed.summary(rows[9:])[1],
            *crossed.summary(rows)[1:],
            pairs,
            returns["near"],
            returns["far"],
        ]
    )
    print("early, late, pooled %, changes, hits, pairs, near, far", result.round(4))
    return result


def main():
    """Score one completed paired trace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace:
        parser.error("Provide a paired mesh trace")
    data, _, events = yaw.load(args.trace)
    first, second, early, late, triples = validate(events)
    results = []
    for calibration in (first, second):
        points = offline.coordinates(data, drift.neutral(calibration))
        results.append(score(data, points, early, late, triples))
    print("passed", passes(*results))


if __name__ == "__main__":
    main()
