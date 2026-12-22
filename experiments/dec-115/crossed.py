"""Audit a crossed pilot without excluding targets or refitting the two frozen methods."""

import argparse
from pathlib import Path

import compare
import numpy as np
import offline
import transfer


def self_test():
    """Check time weighting, the predeclared rule and separation of sensitivity analysis."""
    samples = np.array([[0, 1, 60, 3], [10, 2, 60, 5], [20, 3, 60, 7], [30, 2, 60, 3]])
    targets = [{"use_from_ms": i * 10, "offset_ms": i * 10 + 5, "fx": x, "fy": 0.5} for i, x in enumerate([0, 1, 1, 0])]
    delta = matched_shift(samples, targets[:2], targets[2:])
    np.testing.assert_array_equal(delta, [[1, 0, 0], [1, 0, 2]])
    first = (1000, 900, 600, 1, 1)
    second = (500, 300, 0, 2, 0)
    assert summary([first, second]) == (80, 40, 3, 1)
    assert passes((80, 40, 3, 1), (80, 43, 4, 1), 60, 60)
    assert not passes((80, 40, 3, 1), (80, 42, 3, 1), 60, 60)
    assert not passes((80, 40, 3, 1), (80, 45, 3, 0), 60, 60)
    assert not passes((80, 40, 3, 1), (80, 45, 3, 1), 60, 59)
    tests = [{"round": index} for index in range(1, 10)]
    rows = [first] + [second] * 6 + [first, second]
    assert displaced(tests, rows)[3] == 1
    assert displaced(tests, rows, 8)[3] == 0
    events = [{"use_from_ms": 5, "offset_ms": 10}, {"use_from_ms": 15, "offset_ms": 20}]
    assert ordered(events)
    assert not ordered(events[::-1])
    assert not ordered([events[0], events[0]])
    np.testing.assert_array_equal(inside(np.arange(0, 21, 5), events), [False, True, False, True, False])


def summary(rows):
    """Report coverage and correctness as percentages of all usable time."""
    total, covered, correct, changes, hits = np.sum(rows, axis=0)
    return 100 * covered / total, 100 * correct / total, int(changes), int(hits)


def passes(control, corrected, still_control, still_corrected):
    """Apply the three frozen criteria before rounding or excluding any pose."""
    return corrected[1] >= control[1] + 3 and still_corrected >= still_control and corrected[3] >= control[3]


def displaced(tests, rows, omit=None):
    """Keep all noninitial rounds for the primary test. Omissions are diagnostic only."""
    selected = [row for event, row in zip(tests, rows, strict=True) if event["round"] not in (1, omit)]
    return summary(selected)


def ordered(events):
    """Require positive non-overlapping scoring windows in the metadata."""
    previous = 0
    for event in events:
        if not previous <= event["use_from_ms"] < event["offset_ms"]:
            return False
        previous = event["offset_ms"]
    return True


def inside(times, events):
    """Mask only the scored part of each displayed target."""
    selected = np.zeros(len(times), dtype=bool)
    for event in events:
        selected |= (times >= event["use_from_ms"]) & (times < event["offset_ms"])
    return selected


def matched_shift(samples, reference, group):
    """Subtract reference target medians after restoring matching screen order."""
    lookup = {(event["fx"], event["fy"]): event for event in group}
    paired = [lookup[event["fx"], event["fy"]] for event in reference]
    control = transfer.medians(samples[:, 0], samples[:, 1:], reference)
    return transfer.medians(samples[:, 0], samples[:, 1:], paired) - control


def geometry_report(data, initial, tests):
    """Decompose horizontal ray shifts relative to the neutral round at identical targets."""
    eyes = (data[:, 5:8] + data[:, 8:11]) / 2
    relative = offline.binocular(data, initial)
    x = offline.projection(data, initial, "full")[:, 0]
    samples = np.column_stack((data[:, 0], eyes[:, 0], eyes[:, 2], relative[:, 2], data[:, 2], x - eyes[:, 0], x))
    print(
        "Paired median changes: eye x, depth, binocular depth, horizontal angle, ray offset, intersection x, positive count"
    )
    for number in range(2, 10):
        group = [event for event in tests if event["round"] == number]
        delta = matched_shift(samples, tests[:9], group)
        print(number, np.median(delta, axis=0).round(2), np.sum(delta[:, -1] > 0))


def pose_report(data, events):
    """Print depth and yaw distributions, tracking loss and the share with pose correction active."""
    times = data[:, 0]
    group = data[inside(times, events)]
    valid = np.isfinite(group[:, [1, 2, 7, 10, 11]]).all(axis=1)
    depth = (group[valid, 7] + group[valid, 10]) / 2
    print(events[0]["round"], events[0]["move"], "missing", sum(~valid), "/", len(group))
    if not valid.any():
        return
    print(
        "depth/yaw p10/50/90",
        np.round(np.percentile(depth, [10, 50, 90]), 2),
        np.round(np.percentile(group[valid, 11], [10, 50, 90]), 2),
        "flag %",
        round(100 * np.mean(group[:, -1] == 1), 2),
    )
    yaw = []
    for event in events:
        samples = data[inside(times, [event]), 11]
        yaw.append(np.nanmedian(samples) if np.isfinite(samples).any() else np.nan)
    print("target yaw", np.round(yaw, 1))


def evaluate(trace, tests, omit):
    """Use the original offline evaluator in recorded order. Never pass an omission into the gate."""
    results = []
    for geometry in ("full", "bias"):
        rows = [row for (_, window), row in offline.score(trace, geometry) if window == 5]
        paired = list(zip(tests, rows, strict=True))
        still = summary([row for event, row in paired if event["round"] == 1])
        primary = displaced(tests, rows)
        results.append((primary, still[1]))
        print(geometry, "coverage %, correct %, changes, hits")
        for number in range(1, 10):
            group = [row for event, row in paired if event["round"] == number]
            print(number, np.round(summary(group), 4))
        print("all displaced", np.round(primary, 5))
        if omit is not None:
            print("sensitivity only, excluding", omit, np.round(displaced(tests, rows, omit), 5))
    (control, first), (corrected, second) = results
    print("delta pp", round(corrected[1] - control[1], 5), "passed", passes(control, corrected, first, second))


def main():
    """Require the crossed protocol and the original mesh output including the pose flag."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", type=Path, nargs="?")
    parser.add_argument("--sensitivity", type=int, choices=range(2, 10))
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.trace is None:
        parser.error("Provide a crossed mesh trace")
    stem = args.trace.stem.rsplit("-mesh-", 1)[0]
    video = Path(__file__).resolve().parents[1] / "dec-39" / "rec" / (stem + ".webm")
    meta = compare.dec39.load_meta(video)
    data = np.genfromtxt(args.trace, delimiter=",", skip_header=1)
    if meta.get("mode") != "crossed" or args.trace.name != f"{stem}-mesh-{len(data)}.csv" or data.shape[1] != 24:
        parser.error("Expected a matching crossed recording and mesh trace")
    tests = [event for event in meta["events"] if event["set"] == "eval"]
    offline.validate_crossed(tests)
    if not ordered(tests) or not np.isfinite(data[:, 0]).all():
        parser.error("Invalid evaluation times")
    if [event["round"] for event in tests] != np.repeat(np.arange(1, 10), 9).tolist():
        parser.error("Unexpected round order")
    evaluate(args.trace, tests, args.sensitivity)
    initial = [event for event in meta["events"] if event["set"] == "calib" and event["round"] == 1]
    geometry_report(data, initial, tests)
    for number in range(1, 10):
        pose_report(data, [event for event in tests if event["round"] == number])


if __name__ == "__main__":
    main()
