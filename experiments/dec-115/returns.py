"""Stress-test small return glances by splicing recorded target plateaus at 30 Hz."""

import argparse
from itertools import pairwise
from pathlib import Path

import anchors
import crossed
import grouping
import maps
import numpy as np
import offline
import residual
import yaw


def self_test():
    """Recover a noise-free four-frame excursion with both assignment rules."""
    data = np.zeros((90, 3))
    data[:, 0] = np.arange(90) * 1000 / 30
    data[45:, 1] = 6
    points = np.full((90, 2), 50)
    points[45:, 0] = 90
    first = {"fx": 0.5, "fy": 0.5, "use_from_ms": 0, "offset_ms": 1500}
    second = dict(first, fx=0.9, use_from_ms=1500, offset_ms=3000)
    assert trial(data, points, first, second, 4) == (True, True)
    assert trial(data, points, first, first, 4) is None


def trial(data, points, first, second, count):
    """Use disjoint ends of the first plateau and a central slice of the second."""
    if anchors.strict_cell(first["fx"] * 100, first["fy"] * 100) == anchors.strict_cell(
        second["fx"] * 100, second["fy"] * 100
    ):
        return None
    outer = np.flatnonzero(crossed.inside(data[:, 0], [first]))
    middle = np.flatnonzero(crossed.inside(data[:, 0], [second]))
    if len(outer) < 30 or len(middle) < count:
        raise ValueError("Insufficient plateau")
    start = (len(middle) - count) // 2
    indices = np.r_[outer[:15], middle[start : start + count], outer[-15:]]
    samples = data[indices, :3].copy()
    step = 1000 / 30
    samples[:, 0] = np.arange(len(indices)) * step
    positions = points[indices]
    direct = offline.fixations(samples[:, 0], samples[:, 1:3], positions, 5)
    pooled = list(grouping.grouped(samples, positions, list(maps.bounds(samples))))
    windows = []
    for event, begin, end in [(first, 0, 15), (second, 15, 15 + count), (first, 15 + count, 30 + count)]:
        windows.append(dict(event, use_from_ms=begin * step, offset_ms=end * step))
    return tuple(all(offline.measure(e, fixes)[-1] for e in windows) for fixes in (direct, pooled))


def main():
    """Report contingency tables, counting each ordered pair once per duration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces:
        parser.error("Provide pilot traces")
    tables = {count: np.zeros((2, 2), dtype=int) for count in (4, 8, 15)}
    for trace in args.traces:
        data, _, events = yaw.load(trace)
        points = residual.session(trace)["vertical"]
        tests = [e for e in events if e["set"] == "eval"]
        for first, second in pairwise(tests):
            if first["round"] != second["round"]:
                continue
            for count, table in tables.items():
                pair = trial(data, points, first, second, count)
                if pair:
                    table[int(pair[0]), int(pair[1])] += 1
    print("frames, both miss, gained, lost, both hit")
    for count, table in tables.items():
        print(count, *table.ravel())


if __name__ == "__main__":
    main()
