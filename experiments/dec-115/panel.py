"""Stress-test 3x3 cell sizes by transferring observed screen errors to hypothetical panels."""

import argparse
import json
from pathlib import Path

import eott
import external
import jitter
import numpy as np

SCREEN = np.array([1920, 1080])
PANELS = {"display": SCREEN, "LengthOfLast": np.array([747, 435]), "Palindrome": np.array([791, 210])}


def self_test():
    """Verify strict half-cell limits, missing penalties and uniform-position overlap."""
    residual = np.array([[0, 0], [1, -2], [2, 0], [np.nan, np.nan]])
    # A 2 by 4 pixel cell retains a quarter of its area after a half-cell shift on each axis.
    np.testing.assert_allclose(sensitivity(residual, np.array([6, 12])), [25, 50, 25, 31.25])
    points = np.array([[110, 50], [0, 0], [np.nan, 0]])
    truth = np.array([[90, 50], [-10, 0], [0, 0]])
    np.testing.assert_allclose(errors(points, truth), [[384, 0], [np.nan, np.nan]])


def errors(points, truth):
    """Keep off-screen deviations in full and mark unavailable predictions as missing."""
    valid = jitter.cells(truth) >= 0
    residual = (points[valid] - truth[valid]) * SCREEN / 100
    residual[~np.isfinite(residual).all(1)] = np.nan
    return residual


def sensitivity(residual, panel):
    """Estimate half-cell tolerance and expected overlap under uniform position."""
    if not len(residual):
        raise ValueError("No matching on-screen samples")
    shift = np.abs(residual) / (panel / 3)
    inside = shift < 0.5
    overlap = np.maximum(0, 1 - shift).prod(axis=1)
    overlap[~np.isfinite(overlap)] = 0
    return np.array([*inside.mean(0), inside.all(1).mean(), overlap.mean()]) * 100


def participant(folder, person, size):
    """Estimate residual distributions on the same unique timestamps as the EOTT study."""
    initial, final = external.tasks(folder, person)
    times, variants = external.predict(folder, person, initial, size)
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    samples = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    truth = eott.match(times + (stop - times[-1]), samples)
    results = []
    for points in variants:
        residual = errors(points, truth)
        results.append([sensitivity(residual, panel) for panel in PANELS.values()])
    return np.array(results)


def main():
    """Report person-level means rather than pooling high-frame-rate recordings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("root", nargs="?", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.root:
        parser.error("Provide the DEC-115 rec directory")
    sizes = json.loads((args.root / "external" / "people.json").read_text())
    results = []
    for person in eott.DEVELOPMENT + eott.TEST + external.roster():
        folder = args.root / ("external" if person in sizes else "eott")
        size = sizes.get(person, (1440, 900) if person in eott.LAPTOP else (1920, 1200))
        try:
            results.append(participant(folder, person, size))
        except ValueError as error:
            print(person, "unscored", error)
    if len(results) != 31:
        raise ValueError("Expected the same 31 participants")
    scores = np.array(results)
    for index, name in enumerate(PANELS):
        rows = scores[:, :, index, :]
        print(name, "half cell x/y/both and uniform %", rows.mean(0).round(3))
        print("people at or above 50% joint", (rows[:, :, 2] >= 50).sum(0))


if __name__ == "__main__":
    main()
