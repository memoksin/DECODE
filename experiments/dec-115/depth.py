"""Score the frozen depth and return protocol without training on evaluation points."""

import argparse
from pathlib import Path

import anchors
import crossed
import grouping
import maps
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Reject missing informative returns, one-sided gains and malformed return sequences."""
    control = np.array([60, 30, 40, 35, 7, 5, 3, 2, 1])
    improved = control + [-1, 0, 6, 3, 2, 0, 0, 0, 0]
    assert passes(control, improved)
    for index in (0, 1, 3, 5, 6, 7, 8):
        worse = improved.copy()
        worse[index] -= 1
        assert not passes(control, worse)
    assert not passes(control, improved + [0, 0, 0, 0, 1, 0, 0, 0, 0])
    assert not passes(control - [0, 0, 0, 0, 0, 0, 0, 0, 1], improved)
    points = [
        {"kind": "near", "idx": i, "fx": x, "fy": 0.5, "duration_ms": ms}
        for i, (x, ms) in enumerate([(0.27, 1300), (0.4, 800), (0.27, 1300)])
    ]
    assert valid_return(points)
    assert not valid_return([dict(p, kind="far") for p in points])
    assert not valid_return(points[:2])
    assert not valid_return([points[0], points[1], dict(points[2], fx=0.3)])


def passes(control, proposed):
    """Apply the registered thresholds to unrounded values, requiring informative controls."""
    still, near, far, combined, changes, hits, pairs, short, long = proposed - control
    return (
        min(control[-2:]) > 0
        and still >= -1
        and min(near, far) >= 0
        and combined >= 3
        and changes <= 2
        and min(hits, pairs, short, long) >= 0
    )


def valid_return(points):
    """Check that the middle target crosses a cell and the third repeats the first."""
    if len(points) != 3 or [p["idx"] for p in points] != [0, 1, 2]:
        return False
    if [p["duration_ms"] for p in points] != [1300, 800, 1300] or len({p["kind"] for p in points}) != 1:
        return False
    first, middle, last = [(p["fx"], p["fy"]) for p in points]
    cells = [anchors.strict_cell(100 * x, 100 * y) for x, y in (first, middle)]
    span = sorted(abs(np.subtract(first, middle)))
    expected = {"near": 0.13, "far": 0.64}.get(points[0]["kind"], -1)
    return first == last and None not in cells and cells[0] != cells[1] and np.allclose(span, [0, expected])


def validate(events):
    """Check the order, targets, distances and return sequences before scoring."""
    if len(events) != 72 or not crossed.ordered(events):
        raise ValueError("Incomplete recording")
    probes = events[18:54]
    if any(p["set"] != "return" or p["round"] != 2 or p["requested_cm"] != 60 for p in probes):
        raise ValueError("Invalid probe block")
    triples = [probes[i : i + 3] for i in range(0, 36, 3)]
    if not all(valid_return(group) for group in triples):
        raise ValueError("Malformed return")
    if sorted(group[0]["kind"] for group in triples) != ["far"] * 6 + ["near"] * 6:
        raise ValueError("Unbalanced returns")
    grid = {(p["fx"], p["fy"]) for p in events[9:18]}
    initial = {(p["fx"], p["fy"]) for p in events[:9]}
    if len(initial) != 9 or initial & grid or {anchors.strict_cell(100 * x, 100 * y) for x, y in grid} != set(range(9)):
        raise ValueError("Invalid evaluation grid")
    blocks = [events[9:18], events[54:63], events[63:]]
    distances = [group[0]["requested_cm"] for group in blocks]
    if distances[0] != 60 or set(distances) != {45, 60, 80}:
        raise ValueError("Missing depth")
    for number, distance, group in zip((1, 3, 4), distances, blocks, strict=True):
        if {(p["fx"], p["fy"]) for p in group} != grid:
            raise ValueError("Unmatched test locations")
        if any((e["set"], e["round"], e["requested_cm"]) != ("eval", number, distance) for e in group):
            raise ValueError("Incorrect depth block")
    return dict(zip(distances, blocks, strict=True)), triples


def metrics(fixes, blocks, triples):
    """Measure dwell on long targets separately from strict three-target return hits."""
    percentages = []
    for distance in (60, 45, 80):
        rows = [offline.measure(e, fixes) for e in blocks[distance]]
        summary = crossed.summary(rows)
        print(distance, "coverage %, correct %, changes, hits", np.round(summary, 3))
        percentages.append(summary[1])
    moved = blocks[45] + blocks[80]
    rows = [offline.measure(e, fixes) for e in moved]
    pairs, total = grouping.pair_counts(moved, rows)
    if total != 16:
        raise ValueError("Incomplete transitions")
    returns = {"near": 0, "far": 0}
    details = {}
    for group in triples:
        kind = group[0]["kind"]
        axis = "horizontal" if group[0]["fy"] == group[1]["fy"] else "vertical"
        hit = int(all(offline.measure(e, fixes)[-1] for e in group))
        returns[kind] += hit
        details[kind, axis] = details.get((kind, axis), 0) + hit
    print("returns by axis", details)
    result = np.array([*percentages, *crossed.summary(rows)[1:], pairs, returns["near"], returns["far"]])
    print("combined %, changes, hits, pairs, near and far returns", result[3:].round(4))
    return result


def run(trace):
    """Process the full uninterrupted timeline before using any target boundaries for scoring."""
    data, initial, events = yaw.load(trace)
    blocks, triples = validate(events)
    times = data[:, 0]
    _, flags = transfer.baseline({"times": times, "initial": initial, "data": data})
    for distance, group in blocks.items():
        mask = crossed.inside(times, group)
        print(distance, "pose switch %", round(100 * np.mean(flags[mask]), 2))
    control = offline.coordinates(data, initial)
    vertical = offline.coordinates(data, initial, "bias")
    vertical[:, 0] = control[:, 0]
    original = offline.fixations(times, data[:, 1:3], control, 5)
    pooled = list(grouping.grouped(data, vertical, list(maps.bounds(data))))
    baseline = metrics(original, blocks, triples)
    proposed = metrics(pooled, blocks, triples)
    print("delta pp", round(proposed[3] - baseline[3], 4), "passed", passes(baseline, proposed))


def main():
    """Score one complete mesh trace with its matching pilot JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace:
        parser.error("Provide a depth trace")
    run(args.trace)


if __name__ == "__main__":
    main()
