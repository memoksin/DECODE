"""Score DEC-87 panel targets from one full-screen gaze-nc calibration."""

import argparse
import json
from pathlib import Path

import kkgaze
import numpy as np
import panel


def self_test():
    """Exclude settling, gaps, missing samples, external positions and exact half-cell errors."""
    event = {"onset_ms": 0, "offset_ms": 1000, "idx": 4, "panel": {"x": 50, "y": 20, "w": 300, "h": 150}}
    times = np.array([0, 500, 600, 700, 800, 900])
    points = np.array([[0, 0], [200, 95], [np.nan, 95], [400, 95], [250, 95], [200, 95]])
    np.testing.assert_allclose(measure(event, times, points), [200, 200, 500])
    np.testing.assert_allclose(measure(event, times[:4], points[:4]), [100, 100, 500])


def measure(event, times, points):
    """Return milliseconds in the intended cell, within strict half-cell bounds and scheduled."""
    box = event["panel"]
    cell = np.array([box["w"], box["h"]]) / 3
    units = (points - [box["x"], box["y"]]) / cell
    target = np.array([event["idx"] % 3, event["idx"] // 3])
    start, stop = event["onset_ms"] + 500, event["offset_ms"]
    ends = np.minimum(times + np.median(np.diff(times)), np.r_[times[1:], np.inf])
    weights = np.where(times >= start, np.maximum(0, np.minimum(stop, ends) - times), 0)
    hits = (np.floor(units) == target).all(1)
    near = (np.abs(units - target - 0.5) < 0.5).all(1)
    return np.array([weights[hits].sum(), weights[near].sum(), stop - start])


def score(meta, table):
    """Validate a complete panel protocol before counting any dwell."""
    if meta["mode"] != "panel" or meta["aborted"] or len(kkgaze.calibration_blocks(meta["events"])) != 1:
        raise ValueError("Expected one completed panel session")
    page = np.array([meta["screen"]["view_w"], meta["screen"]["view_h"]])
    times = table[:, 0]
    if len(times) < 2 or table.shape[1] != 5 or not np.isfinite(times).all() or (np.diff(times) < 0).any():
        raise ValueError("Invalid single-block prediction trace")
    points = table[:, 1:3] * page / 100
    for name in ("LengthOfLast", "Palindrome"):
        events = [e for e in meta["events"] if e.get("panel", {}).get("name") == name]
        if sorted(e["idx"] for e in events) != list(range(9)):
            raise ValueError("Missing or repeated targets")
        for event in events:
            validate(event, page, panel.PANELS[name])
        hits, near, total = np.sum([measure(e, times, points) for e in events], axis=0)
        yield name, 100 * hits / total, 100 * near / total


def validate(event, page, size):
    """Require the specified centered panel and its intended cell center."""
    box = event["panel"]
    origin = np.array([box["x"], box["y"]])
    index = event["idx"]
    center = origin + (np.array([index % 3, index // 3]) + 0.5) * size / 3
    if not np.array_equal([box["w"], box["h"]], size) or not np.allclose(origin, (page - size) / 2):
        raise ValueError("Unexpected panel bounds")
    if event["offset_ms"] <= event["onset_ms"] + 500 or not np.allclose(center, page * [event["fx"], event["fy"]]):
        raise ValueError("Invalid target")


def main():
    """Read the pilot JSON and the corresponding local gaze-nc output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("session", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.session:
        parser.error("Provide the panel pilot JSON")
    path = kkgaze.HERE / "rec" / f"{args.session.stem}-kk-gaze-nc.csv"
    table = np.genfromtxt(path, delimiter=",", skip_header=1, ndmin=2)
    rows = list(score(json.loads(args.session.read_text()), table))
    for name, hits, near in rows:
        print(name, f"cell {hits:.2f}% half-cell {near:.2f}%")
    print("passes", all(min(hits, near) >= 50 for _, hits, near in rows))


if __name__ == "__main__":
    main()
