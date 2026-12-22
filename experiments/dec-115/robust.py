"""Audit one-point trimming in the nine-target calibration and signed return movements."""

import argparse
from pathlib import Path

import anchors
import crossed
import depth
import grouping
import movement
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Recover a contaminated grid, reject degeneracy and require both movement signs."""
    assert split([{"round": 4, "move": "still"}, {"round": 5, "move": "turn-left"}])[0] == [
        {"round": 4, "move": "still"}
    ]
    points = np.array([[10, 20], [30, 40], [50, 60]])
    iris = np.array([[-10, 21], [35, 41], [np.nan, 61]])
    actual = horizontal(points, iris, np.array([False, True, False]))
    np.testing.assert_equal(actual, [[-10, 20], [30, 40], [50, 60]])
    assert points[0, 0] == 10
    grid = np.indices((3, 3)).reshape(2, -1).T.astype(float)
    labels = grid * 40 + 10
    observed = grid.copy()
    observed[3] = [8, 8]
    mapping, skipped = trimmed(observed, labels)
    assert skipped == 3
    np.testing.assert_allclose(mapping(grid, None), labels)
    try:
        trimmed(grid * 0, labels)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted collapsed grid")
    assert follows(np.array([1, 3, 2]), 1)
    assert follows(np.array([3, 1, 2]), -1)
    assert not follows(np.array([1, 2, 2]), 1)
    assert not follows(np.array([1, 3, 4]), 1)
    assert not follows(np.array([1, np.nan, 2]), 1)


def trimmed(observed, labels):
    """Fit the eight-target subset with least squared residual, breaking ties by index."""
    if len(observed) != 9 or not np.isfinite(observed).all():
        raise ValueError("Expected nine finite calibration observations")
    best = None
    loss = np.inf
    for index in range(9):
        keep = np.arange(9) != index
        mapping = anchors.affine(observed[keep], labels[keep])
        if mapping is None:
            continue
        residual = mapping(observed[keep], None) - labels[keep]
        score = np.sum(residual**2)
        if score < loss:
            loss = score
            best = mapping, index
    if best is None:
        raise ValueError("Degenerate calibration")
    return best


def coordinates(data, initial):
    """Trim the angle and ray fits independently while keeping the original pose gate."""
    times = data[:, 0]
    labels = np.array([[event["fx"], event["fy"]] for event in initial]) * 100
    _, changed = transfer.baseline({"times": times, "data": data, "initial": initial})
    predictions = []
    skipped = []
    for features in (data[:, 1:3], offline.projection(data, initial, "full")):
        mapping, index = trimmed(transfer.medians(times, features, initial), labels)
        predictions.append(mapping(features, None))
        skipped.append(index + 1)
    return transfer.switch(changed, *predictions), skipped


def follows(values, direction):
    """Check that the middle coordinate moves in the expected direction from both endpoints."""
    return bool(np.all((values[1] - values[[0, 2]]) * direction > 0))


def directions(times, points, triples):
    """Count signed excursions in known windows without requiring correct absolute cells."""
    counts = {}
    for group in triples:
        first, middle, _ = group
        axis = int(first["fx"] == middle["fx"])
        key = ("fx", "fy")[axis]
        values = transfer.medians(times, points[:, axis], group)
        label = (first["kind"], key)
        counts[label] = counts.get(label, 0) + int(follows(values, middle[key] - first[key]))
    return counts


def scores(data, points, events):
    """Measure one session with the same missing-time penalty and within-round pairs."""
    fixes = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
    rows = [offline.measure(event, fixes) for event in events]
    return [*crossed.summary(rows), *grouping.pair_counts(events, rows)]


def split(tests):
    """Use requested motion because the yaw session starts evaluation in round four."""
    still = [event for event in tests if event.get("move", "still") == "still"]
    moved = [event for event in tests if event.get("move", "still") != "still"]
    return still, moved


def horizontal(control, iris, changed):
    """Replace only valid horizontal estimates in the direct-angle branch."""
    result = control.copy()
    valid = ~changed & np.isfinite(iris[:, 0]) & np.isfinite(control[:, 0])
    result[valid, 0] = iris[valid, 0]
    return result


def evaluate(trace, totals, use_iris):
    """Separate standard two-round pilots from displaced sessions and depth probes."""
    data, initial, events = yaw.load(trace)
    tests = [event for event in events if event["set"] == "eval"]
    still, moved = split(tests)
    control = offline.coordinates(data, initial)
    if use_iris:
        _, changed = transfer.baseline({"times": data[:, 0], "initial": initial, "data": data})
        proposed = horizontal(control, movement.iris_coordinates(trace, data[:, 0], initial), changed)
        print(trace.stem, "horizontal iris")
    else:
        proposed, skipped = coordinates(data, initial)
        print(trace.stem, "omitted angle/ray", skipped)
    for name, group in (("still", still), ("moved", moved)):
        if group:
            rows = [scores(data, points, group) for points in (control, proposed)]
            totals[name].append(rows)
            print(name, len(group), np.round(rows, 3).tolist())
    if any(event["set"] == "return" for event in events):
        blocks, triples = depth.validate(events)
        for points in (control, proposed):
            print("directions", directions(data[:, 0], points, triples))
            depth.metrics(offline.fixations(data[:, 0], data[:, 1:3], points, 5), blocks, triples)


def main():
    """Report equally weighted session means and raw counts per arm."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    parser.add_argument("--iris", action="store_true", help="Test horizontal iris instead of trimming")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one trace per session")
    totals = {"still": [], "moved": []}
    for trace in args.traces:
        evaluate(trace, totals, args.iris)
    for name, rows in totals.items():
        if rows:
            values = np.array(rows)
            print(name, "coverage/dwell", values[:, :, :2].mean(0), "improved", sum(values[:, 1, 1] > values[:, 0, 1]))
            print("changes/hits/pairs/eligible", values[:, :, 2:].sum(0))


if __name__ == "__main__":
    main()
