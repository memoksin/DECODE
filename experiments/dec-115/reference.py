"""Evaluate STA-DS on Peitek code windows, holding out each Developer in turn."""

import argparse
import csv
import sys
from math import ceil
from pathlib import Path

import eott
import external
import jitter
import numpy as np
import panel

HERE = Path(__file__).resolve().parent
sys.path.extend(str(HERE.parent / folder) for folder in ("dec-63", "dec-66", "dec-84"))
import fixations
import run_sta
import to_aoi

GROUPS = ("novice", "experienced")
SCREEN = np.array([1920, 1080])


def self_test():
    """Check gaze validity, gap handling, panel bounds, held-out identities and ties."""
    row = ["", "1", "0", "", "", "", "(0.5, 0.5)", "(0.1, 0.1)", "1000"]
    np.testing.assert_equal(sample(row), [1, 960, 540])
    row[2] = "1"
    np.testing.assert_allclose(sample(row), [1, 576, 324])
    row[1] = row[2] = "0"
    assert sample(row) is None
    data = np.column_stack((np.arange(0, 204, 4), np.tile([960, 540], (51, 1))))
    assert shifted_path(centers_of(data, 75), [747, 435], [0, 0]) == [["E", 200]]
    data[25:, 0] += 30
    assert shifted_path(centers_of(data, 75), [747, 435], [0, 0]) == [["E", 100]]
    data[:, 1] = 50
    assert not shifted_path(centers_of(data, 75), [747, 435], [0, 0])
    groups = {1: "novice", 2: "experienced", 3: "novice"}
    paths = {1: [["B", 100]], 2: [["C", 100]], 3: [["D", 100]]}
    assert training(paths, groups, 1, "novice") == {3: paths[3]}
    assert training(paths, groups, 1, "experienced") == {2: paths[2]}
    assert decision([50, 50]) == 2
    assert decision([50, 60]) == 1
    assert decision([50, 0]) == 0
    assert agreement([0, 0, 1, 2], [1, 2, 1, 1]) == (2, 1)
    assert agreement([0, 1], [1, 0]) == (2, 0)
    centers = [(960, 540, 100), (550, 540, 150)]
    assert shifted_path(centers, [747, 435], [100, 0]) == [["E", 100], ["D", 150]]
    assert shifted_path(centers, [747, 435], [500, 0]) == [["E", 150]]
    np.testing.assert_equal(impact([0, 1, 2], [[0, 1, 0], [1, 2, 1]]), [2, 1, 1])


def sample(row):
    """Average finite valid eyes and convert microseconds to ms and screen fractions to px."""
    eyes = []
    for side in (0, 1):
        if row[1 + side] == "1":
            x, y = row[6 + side].strip("()").split(",")
            point = [float(x), float(y)]
            if np.isfinite(point).all():
                eyes.append(point)
    if not eyes:
        return None
    return [int(row[8]) / 1000, *np.mean(eyes, axis=0) * SCREEN]


def load_window(path):
    """Read an already time-sliced experiment_data.csv, excluding invalid eyes."""
    samples = []
    with path.open() as source:
        for row in csv.reader(source, delimiter=";"):
            point = sample(row)
            if point is not None:
                samples.append(point)
    data = np.array(samples).reshape(-1, 3)
    if np.any(np.diff(data[:, 0]) < 0):
        raise ValueError(f"Unordered timestamps in {path}")
    return data


def centers_of(data, dispersion):
    """Run I-DT before applying the panel boundary or simulated test offset."""
    result = []
    cuts = np.flatnonzero(np.diff(data[:, 0]) > 20) + 1
    for run in np.split(data, cuts):
        for first, last in fixations.idt(run[:, 0], run[:, 1:], dispersion, 100):
            x, y = np.median(run[first : last + 1, 1:], axis=0)
            result.append((x, y, round(run[last, 0] - run[first, 0])))
    return result


def shifted_path(centers, size, offset):
    """Keep fixations in the panel after adding a single signed error vector."""
    bounds = [*((SCREEN - size) / 2), *((SCREEN + size) / 2)]
    result = []
    for x, y, duration in centers:
        cell = to_aoi.cell_of(x + offset[0], y + offset[1], bounds)
        if cell is not None:
            result.append([chr(65 + cell), duration])
    return result


def training(paths, groups, held_out, group):
    """Exclude the test identity before group path construction or tolerance selection."""
    return {pid: path for pid, path in paths.items() if pid != held_out and groups[pid] == group}


def trend(sta, paths):
    """Maximize training median similarity, breaking ties in favor of higher tolerance."""
    if not paths:
        return []
    strings = sta.getStringSequences(paths)
    # Both STA thresholds compare integer counts against tolerance times group size.
    levels = {ceil(pct / 100 * len(paths)): pct / 100 for pct in range(50, 100)}
    results = []
    for level in levels.values():
        path = sta.STA(paths, level)
        results.append((path, sta.computeSimilarity(strings, path), level))
    return max(results, key=run_sta.result_sort_key)[0]


def decision(scores):
    """Return column 0 or 1 for the closer group, 2 for an exact tie."""
    return 2 if scores[0] == scores[1] else int(np.argmax(scores))


def classify(sta, path, trends):
    """Compare a test sequence with both paths or abstain on insufficient data."""
    if len(path) < 3 or not all(trends):
        return 2
    test = sta.getStringSequences({0: path})
    return decision([sta.computeSimilarity(test, path)[0] for path in trends])


def evaluate(sta, paths, groups):
    """Keep the two training-only paths for each eligible held-out person."""
    cache = {}
    predictions, models = {}, {}
    for pid in groups:
        trends = []
        if pid in paths:
            for label in GROUPS:
                train = training(paths, groups, pid, label)
                key = (label, tuple(train))
                if key not in cache:
                    cache[key] = trend(sta, train)
                trends.append(cache[key])
        models[pid] = trends
        predictions[pid] = classify(sta, paths.get(pid, []), trends)
    return predictions, models


def impact(baseline, shifted):
    """Count retained decisions, reversals and losses over originally decided cases."""
    keep = np.array(baseline) < 2
    original = np.array(baseline)[keep]
    changed = np.array(shifted)[:, keep]
    return np.array([(changed == original).sum(), (changed == 1 - original).sum(), (changed == 2).sum()])


def offsets(root):
    """Compute one median gaze-nc error per EOTT person using the original end alignment."""
    errors = []
    for path in sorted(root.glob("*/p*-final-kk-m68.csv")):
        person = path.name.split("-")[0]
        if person in ("p33", "p54"):
            continue
        _, final = external.tasks(path.parent, person)
        start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
        data = eott.collapse(np.loadtxt(path, delimiter=","))
        times = data[:, 0]
        samples = eott.reference(path.parent / f"{person}-tobii.txt", start, stop)
        truth = eott.match(times + (stop - times[-1]), samples)
        points = jitter.stabilize(times, data[:, 1:], data[:, 1:])[0]
        errors.append(np.nanmedian(panel.errors(points, truth), axis=0))
    if len(errors) != 31 or not np.isfinite(errors).all():
        raise ValueError("Expected 31 finite EOTT offsets")
    return errors


def stress(sta, predictions, models, centers, size, errors):
    """Shift the held-out person only, keeping every group path unchanged."""
    shifted = []
    for offset in errors:
        row = []
        for pid, prediction in predictions.items():
            if prediction == 2:
                row.append(2)
            else:
                path = shifted_path(centers[pid], size, offset)
                row.append(classify(sta, path, models[pid]))
        shifted.append(row)
    print("retained, reversed, lost", impact(list(predictions.values()), shifted), flush=True)


def agreement(first, second):
    """Count common decisions and unchanged labels on the same roster."""
    pairs = np.column_stack((first, second))
    common = pairs[(pairs < 2).all(axis=1)]
    return len(common), int((common[:, 0] == common[:, 1]).sum())


def report(sta, root, snippet, groups, errors):
    """Compare fixed dispersions on the same roster, without tuning on test outcomes."""
    windows = {}
    for pid in groups:
        folder_id = 18 if pid == 19 else pid
        source = root / f"{folder_id:02}{snippet[0]}.csv"
        if source.exists():
            windows[pid] = load_window(source)
    print(snippet, "missing", sorted(groups.keys() - windows.keys()), flush=True)
    baseline = []
    for dispersion in (75, 50, 100):
        centers = {}
        paths = {}
        for pid, data in windows.items():
            centers[pid] = centers_of(data, dispersion)
            path = shifted_path(centers[pid], panel.PANELS[snippet], [0, 0])
            if len(path) >= 3:
                paths[pid] = path
        predictions, models = evaluate(sta, paths, groups)
        counts = np.zeros((2, 3), dtype=int)
        for pid, prediction in predictions.items():
            counts[GROUPS.index(groups[pid]), prediction] += 1
        if dispersion == 75:
            baseline = list(predictions.values())
            if errors:
                stress(sta, predictions, models, centers, panel.PANELS[snippet], errors)
        else:
            print("common, unchanged vs 75 px", agreement(baseline, list(predictions.values())))
        correct = counts.diagonal()
        decided = counts[:, :2].sum(1)
        balanced = np.mean(correct / decided) if decided.all() else None
        print(
            dispersion,
            len(paths),
            counts.tolist(),
            decided.sum() / len(groups),
            balanced,
            np.mean(correct / counts.sum(1)),
            flush=True,
        )


def main():
    """Load the pinned local STA implementation and DEC-87 eligible participants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("root", nargs="?", type=Path)
    parser.add_argument("--eott", type=Path, help="DEC-115 rec directory for the signed offset test")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.root:
        parser.error("Provide the directory of Peitek code windows")
    sta = run_sta.load_sta_module(HERE.parents[1] / "local/dec-63/sta/sta-ds/sta-ds-custom-participantbased.py")
    sta.AoINames = list("ABCDEFGHI")
    with (HERE.parents[1] / "src/dataset/code_participants.csv").open() as source:
        rows = list(csv.DictReader(source))
    print("px, paths, counts [novice, experienced, abstain] by group, coverage, balanced decided, balanced all")
    errors = offsets(args.eott) if args.eott else []
    for snippet in ("LengthOfLast", "Palindrome"):
        groups = {int(row["participant"]): row["group"] for row in rows if row["snippet"] == snippet}
        report(sta, args.root, snippet, groups, errors)


if __name__ == "__main__":
    main()
