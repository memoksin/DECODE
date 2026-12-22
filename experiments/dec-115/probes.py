"""Separate direction, absolute location and fixation errors on paired return trials."""

import argparse
from pathlib import Path

import anchors
import depth
import drift
import maps
import movement
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Detect correct motion despite position bias, missing data and collapsed visits."""
    grid = np.indices((3, 3)).reshape(2, -1).T
    assert calibration_error(grid, grid * 40 + 10) < 1e-8
    group = [{"fx": x, "fy": 0.5} for x in (0.27, 0.4, 0.27)]
    points = np.array(drift.positions(group)) * 100
    assert compare(group, points) == (True, True)
    assert compare(group, points + [20, 0]) == (True, False)
    assert compare(group, points * 0) == (False, False)
    points[1] = np.nan
    assert compare(group, points) == (False, False)


def calibration_error(angles, labels):
    """Leave each calibration point out once and summarize its screen distance."""
    errors = []
    for index, value in enumerate(angles):
        keep = np.arange(len(angles)) != index
        point = maps.affine(angles[keep], labels[keep], value)
        errors.append(np.linalg.norm(point - labels[index]))
    return np.median(errors)


def compare(group, points):
    """Score the dominant component on both legs separately from three strict cells."""
    if not np.isfinite(points).all():
        return False, False
    signs = [movement.direction(delta) for delta in np.diff(points, axis=0)]
    labels = np.array(drift.positions(group)) * 100
    expected = [anchors.strict_cell(*target) for target in labels]
    actual = [anchors.strict_cell(*point) for point in points]
    return signs == movement.expected(group), expected == actual


def probe_scores(data, calibration, triples):
    """Report each movement size, keeping the complete timeline for I-DT."""
    times = data[:, 0]
    points = offline.coordinates(data, drift.neutral(calibration))
    fixes = offline.fixations(times, data[:, 1:3], points, 5)
    for kind in ("near", "far"):
        results = []
        offsets = []
        for group in triples:
            if group[0]["kind"] != kind:
                continue
            centers = transfer.medians(times, points, group)
            direction, location = compare(group, centers)
            hits = [offline.measure(event, fixes)[-1] for event in group]
            results.append([direction, location, all(hits), *hits])
            offsets.extend(centers - np.array(drift.positions(group)) * 100)
        print(
            kind, "direction, location, I-DT, A/B/A", np.sum(results, 0), "median bias", np.median(offsets, 0).round(2)
        )


def evaluate(trace):
    """Use only the calibration preceding each block for prospective scores."""
    data, initial, events = yaw.load(trace)
    print(trace.stem)
    if any(event.get("requested_cm") in (45, 80) for event in events):
        _, triples = depth.validate(events)
        probe_scores(data, initial, triples)
        return
    for calibration, _, triples in drift.validate(events):
        angles = transfer.medians(data[:, 0], data[:, 1:3], calibration)
        labels = np.array(drift.positions(calibration)) * 100
        print("round", calibration[0]["round"], "calibration error", round(calibration_error(angles, labels), 3))
        if triples:
            probe_scores(data, calibration, triples)


def main():
    """Run on paired standard, drift or depth traces."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one trace per session")
    for trace in args.traces:
        evaluate(trace)


if __name__ == "__main__":
    main()
