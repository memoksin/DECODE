"""Compare directed full-screen cell transitions against Tobii on cached EOTT trials."""

import argparse
import json
from pathlib import Path

import eott
import external
import jitter
import numpy as np


def self_test():
    """Check short intermediate cells, gaps, timing, direction and one-to-one matching."""
    times = np.arange(8) * 50
    cells = np.array([0, 0, 0, 1, 2, 2, 2, 2])
    assert transitions(times, cells) == [(200, 0, 2)]
    assert not transitions(times, np.where(cells == 1, -1, cells))
    assert not transitions(times * 2, cells)
    assert not transitions(times, cells, 200)
    assert not transitions(times + [0, 0, 0, 0, 50, 50, 50, 50], cells)
    assert not transitions(times, np.where(cells == 2, 0, cells))
    points = np.array([[30, 20], [34, 20], [36, 20], [32, 20], [30, 20], [34, 20], [np.nan, 0], [34, 20]])
    np.testing.assert_equal(guarded_cells(times, points), [0, 0, 1, 1, 0, 0, -1, 1])
    np.testing.assert_equal(guarded_cells(times * 2, points), jitter.cells(points))
    reference = [(200, 0, 2)]
    assert matches(reference, [(100, 0, 2), (300, 0, 2)], 100) == 1
    assert matches(reference, [(99, 0, 2), (200, 2, 0)], 100) == 0


def guarded_cells(times, points):
    """Keep the previous cell within a five-percent cell margin, resetting on gaps."""
    cells = jitter.cells(points)
    for index in range(1, len(times)):
        previous = cells[index - 1]
        if cells[index] < 0 or previous < 0 or times[index] - times[index - 1] > 80:
            continue
        center = np.array([previous % 3, previous // 3]) + 0.5
        if np.all(np.abs(points[index] * 0.03 - center) <= 0.55):
            cells[index] = previous
    return cells


def transitions(times, cells, dwell_ms=100):
    """Time each change at entry into the next stable cell, never crossing missing data."""
    changes = (np.diff(cells) != 0) | (np.diff(times) > 80)
    events = []
    previous = None
    for run in np.split(np.arange(len(times)), np.flatnonzero(changes) + 1):
        first, last = run[0], run[-1]
        cell = cells[first]
        if cell < 0 or (first and times[first] - times[first - 1] > 80):
            previous = None
        if cell < 0 or times[last] - times[first] < dwell_ms:
            continue
        if previous is not None and cell != cells[previous] and times[first] - times[previous] <= 200:
            events.append((times[first], cells[previous], cell))
        previous = last
    return events


def matches(reference, predicted, tolerance):
    """Match the earliest compatible prediction per directed pair without reuse."""
    remaining = predicted.copy()
    count = 0
    for stamp, source, target in reference:
        for index, (time, start, end) in enumerate(remaining):
            if (source, target) == (start, end) and abs(time - stamp) <= tolerance:
                remaining.pop(index)
                count += 1
                break
    return count


def participant(path, sizes):
    """Score both arms on the same end-aligned, on-screen Tobii timestamps."""
    folder = path.parent
    person = path.name.split("-")[0]
    initial, final = external.tasks(folder, person)
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    data = eott.collapse(np.loadtxt(path, delimiter=","))
    times = data[:, 0]
    samples = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    truth = jitter.cells(eott.match(times + (stop - times[-1]), samples))
    if not (truth >= 0).any():
        raise ValueError("No on-screen references")
    size = np.array(sizes.get(person, (1440, 900) if person in eott.LAPTOP else (1920, 1200)))
    clock, (_, ensemble) = external.predict(folder, person, initial, size)
    np.testing.assert_allclose(clock, times, atol=0.01, rtol=0)
    model = jitter.stabilize(times, data[:, 1:], data[:, 1:])[0]
    rows = []
    baseline = jitter.cells(model)
    variants = [
        (100, 100, jitter.cells(ensemble)),
        (100, 100, baseline),
        (200, 200, jitter.cells(ensemble)),
        (200, 200, baseline),
        (100, 200, baseline),
        (100, 100, guarded_cells(times, model)),
    ]
    for reference_ms, predicted_ms, cells in variants:
        reference = transitions(times, truth, reference_ms)
        predicted = transitions(times, np.where(truth >= 0, cells, -1), predicted_ms)
        hits = [matches(reference, predicted, limit) for limit in (100, 200, 300)]
        rows.append([len(reference), len(predicted), *hits])
    return np.array(rows, dtype=int)


def main():
    """Report per-person and pooled transition counts for the original cohort."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("root", nargs="?", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.root:
        parser.error("Provide the DEC-115 rec directory")
    sizes = json.loads((args.root / "external" / "people.json").read_text())
    rows = []
    for path in sorted(args.root.glob("*/p*-final-kk-m68.csv")):
        try:
            row = participant(path, sizes)
        except ValueError as error:
            if str(error) not in ("No matching Tobii data", "No on-screen references"):
                raise
            print(path.stem, error)
            continue
        print(path.stem, row.tolist())
        rows.append(row)
    if len(rows) != 31:
        raise ValueError("Expected 31 scored participants")
    scores = np.array(rows)
    print("100 then 200 ms dwell, each ensemble / gaze-nc: reference, predicted, hits within 100 / 200 / 300 ms")
    print("last two rows: fixed 100 ms reference vs gaze-nc with 200 ms dwell or 5% margin")
    print(scores.sum(0))


if __name__ == "__main__":
    main()
