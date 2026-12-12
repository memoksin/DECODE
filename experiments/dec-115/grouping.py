"""Audit adjacent fixation grouping without filling gaps or using target boundaries."""

import argparse
from pathlib import Path

import anchors
import crossed
import maps
import numpy as np
import offline
import residual
import yaw


def self_test():
    """Preserve a quick return, reject tracking gaps and expose small boundary losses."""
    data = np.zeros((30, 3))
    data[:, 0] = np.arange(30) * 1000 / 30
    data[10:14, 1] = 6
    points = np.full((30, 2), 50.0)
    points[10:14, 0] = 90
    intervals = list(maps.bounds(data))
    assert [row[-1] for row in grouped(data, points, intervals)] == [4, 5, 4]
    data[10:14, 1] = 2
    points[10:14, 0] = 68
    assert [row[-1] for row in grouped(data, points, intervals)] == [4, 4, 4]
    points[10:14, 0] = 105
    assert [row[-1] for row in grouped(data, points, intervals)] == [4, None, 4]
    gap = [(0, 8, 0, 266), (10, 14, 333, 466)]
    points[10:14, 0] = 68
    data[8, 1] = np.nan
    assert [row[-1] for row in grouped(data, points, gap)] == [4, 5]
    data[8, 1] = 0
    assert [row[-1] for row in grouped(data, points, gap)] == [4, 4]


def disconnected(data, previous, current):
    """Stop grouping at a tracking failure, timestamp jump or long fixation gap."""
    start = previous[1] - 1
    end = current[0] + 1
    span = data[start:end, :3]
    return current[2] - previous[3] > 80 or not np.isfinite(span).all() or np.any(np.diff(span[:, 0]) > 80)


def emit(points, group):
    """Use a common location but retain every original duration."""
    samples = np.vstack([points[first:stop] for first, stop, _, _ in group])
    cell = anchors.strict_cell(*np.median(samples, axis=0))
    for _, _, start, end in group:
        yield start, end, cell


def grouped(data, points, intervals):
    """Bound dispersion over the entire group so gradual drift cannot bridge large jumps."""
    group = []
    low = high = None
    for interval in intervals:
        first, stop, start, end = interval
        outside = anchors.strict_cell(*np.median(points[first:stop], axis=0)) is None
        angle = np.median(data[first:stop, 1:3], axis=0)
        if group:
            spread = np.maximum(high, angle) - np.minimum(low, angle)
            if outside or spread.sum() > 3 or disconnected(data, group[-1], interval):
                yield from emit(points, group)
                group = []
        if outside:
            yield start, end, None
            continue
        low = np.minimum(low, angle) if group else angle
        high = np.maximum(high, angle) if group else angle
        group.append(interval)
    if group:
        yield from emit(points, group)


def pair_counts(events, rows):
    """Count successive distinct targets both scored correctly within each round."""
    hits = total = 0
    cells = [anchors.strict_cell(100 * e["fx"], 100 * e["fy"]) for e in events]
    for i in range(1, len(events)):
        if events[i]["round"] == events[i - 1]["round"] and cells[i] != cells[i - 1]:
            total += 1
            hits += rows[i - 1][-1] * rows[i][-1]
    return hits, total


def evaluate(trace):
    """Compare the two projections with and without location pooling."""
    session = residual.session(trace)
    data, _, _ = yaw.load(trace)
    results = {"still": [], "moved": []}
    for projection in ("full", "vertical"):
        points = session[projection]
        original = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
        pooled = list(grouped(data, points, session["intervals"]))
        assert [x[:2] for x in original] == [x[:2] for x in pooled]
        assert [x[2] is None for x in original] == [x[2] is None for x in pooled]
        for fixes in (original, pooled):
            for key, metrics in results.items():
                events = session[key]
                if events:
                    rows = [offline.measure(e, fixes) for e in events]
                    metrics.append([*crossed.summary(rows)[1:], *pair_counts(events, rows)])
    return results


def main():
    """Aggregate equally across recordings for dwell and sum raw counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({p.stem.rsplit("-", 2)[0] for p in args.traces}) != len(args.traces):
        parser.error("Provide one trace per recording")
    totals = {"still": [], "moved": []}
    for trace in args.traces:
        for key, rows in evaluate(trace).items():
            if rows:
                print(trace.stem, key, np.round(rows, 3).tolist())
                totals[key].append(rows)
    for key, values in totals.items():
        if values:
            scores = np.array(values)
            print(key, scores[:, :, 0].mean(0), scores[:, :, 1:].sum(0), (scores[:, :, 0] > scores[:, :1, 0]).sum(0))


if __name__ == "__main__":
    main()
