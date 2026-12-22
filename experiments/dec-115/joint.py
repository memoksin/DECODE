"""Use equal calibration-target weights while retaining within-target feature variation."""

import argparse
import json
from pathlib import Path

import binocular
import drift
import eott
import external
import jitter
import maps
import numpy as np
import relative
import yaw


def self_test():
    """Give each target one vote, preserve missing samples and fail on rank deficiency."""
    features = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float)
    targets = features * 10
    targets[3] += 5
    groups = [features[i : i + 1] for i in range(4)]
    expected = maps.affine(features, targets, features)
    groups[0] = np.repeat(groups[0], 10, axis=0)
    np.testing.assert_allclose(weighted(groups, targets, features), expected)
    groups[1] = np.empty((0, 2))
    try:
        weighted(groups, targets, features)
    except ValueError:
        pass
    else:
        raise AssertionError("Missing target accepted")
    flat = [np.zeros((2, 2)) for _ in range(4)]
    try:
        weighted(flat, targets, features)
    except ValueError:
        return
    raise AssertionError("Rank-deficient calibration accepted")


def weighted(groups, targets, features):
    """Fit weighted least squares with unit total squared loss weight per target."""
    design, labels = [], []
    for group, target in zip(groups, targets, strict=True):
        if not len(group):
            raise ValueError("Missing calibration samples")
        scale = np.sqrt(len(group))
        design.append(np.column_stack((group, np.ones(len(group)))) / scale)
        labels.append(np.tile(target, (len(group), 1)) / scale)
    weights, _, rank, _ = np.linalg.lstsq(np.vstack(design), np.vstack(labels), rcond=None)
    if rank != features.shape[1] + 1:
        raise ValueError("Rank-deficient calibration")
    return features @ weights[:-1] + weights[-1]


def estimates(times, calibration, windows, test):
    """Form a common complete-case calibration before fitting the three arms."""
    groups, targets = [], []
    valid = np.isfinite(calibration).all(1)
    for start, end, target in windows:
        samples = calibration[(times >= start) & (times < end) & valid]
        if not len(samples):
            raise ValueError("Missing paired calibration")
        groups.append(samples)
        targets.append(target)
    labels = np.asarray(targets)
    medians = np.array([np.median(group, axis=0) for group in groups])
    original, separate = [], []
    for columns in (slice(0, 2), slice(2, 4)):
        original.append(maps.affine(medians[:, columns], labels, test[:, columns]))
        parts = [group[:, columns] for group in groups]
        separate.append(weighted(parts, labels, test[:, columns]))
    return binocular.combine(*original), binocular.combine(*separate), weighted(groups, labels, test)


def pilot(trace):
    """Evaluate every return and long target in the previously scored 60 cm blocks."""
    data, _, events = yaw.load(trace)
    path = trace.with_name(trace.stem.rsplit("-", 2)[0] + "-frontal.csv")
    archived = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(data[:, 0], archived[:, 0], atol=0.1)
    features = np.column_stack((data[:, 1:3], archived[:, 1:3]))
    for block in relative.blocks(events):
        windows = []
        for event in block[0]:
            target = np.array([event["fx"], event["fy"]]) * 100
            windows.append((event["use_from_ms"], event["offset_ms"], target))
        arms = estimates(data[:, 0], features, windows, features)
        rows = np.array([drift.score(data, arm, block) for arm in arms])
        print(trace.stem, block[1][0]["round"], rows.round(3).tolist())
        yield rows


def participant(folder, person, size):
    """Keep calibration and evaluation recordings separate for each EOTT participant."""
    initial, final = external.tasks(folder, person)
    face, eyes = binocular.traces(folder, person + "-start")
    clicks = eott.last_clicks(face, initial, size, True)
    windows = [(stamp - 200, stamp, target) for stamp, target in clicks]
    calibration = np.column_stack((face[:, 1:], eyes[:, 1:]))
    angles, vectors = binocular.traces(folder, person + "-final")
    features = np.column_stack((angles[:, 1:], vectors[:, 1:]))
    arms = estimates(face[:, 0], calibration, windows, features)
    # Assert that shared sampling did not change the original medians.
    times, original = external.predict(folder, person, initial, size)
    predictions = [jitter.stabilize(times, points, points)[0] for points in arms]
    np.testing.assert_allclose(predictions[0], original[1], atol=1e-6)
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    samples = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    truth = eott.match(times + (stop - times[-1]), samples)
    rows = np.array([eott.score(times, points, truth, size) for points in predictions])
    rows[:, 3] *= 100 / np.linalg.norm(size)
    return rows


def cohort(root):
    """Account for all 51 identifiers, with no cross-person training."""
    sizes = json.loads((root / "external" / "people.json").read_text())
    for person in eott.DEVELOPMENT + eott.TEST + external.roster():
        folder = root / ("external" if person in sizes else "eott")
        size = sizes.get(person, (1440, 900) if person in eott.LAPTOP else (1920, 1200))
        try:
            rows = participant(folder, person, size)
        except ValueError as error:
            print(person, "unscored", error)
        else:
            print(person, "agreement", rows[:, 2].round(2), flush=True)
            yield rows


def main():
    """Summarize paired results across blocks or people, without optimizing weights."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--cohort", type=Path)
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.cohort:
        scores = np.array(list(cohort(args.cohort)))
        if len(scores) != 31:
            raise ValueError("Expected the same 31 participants")
        print("means", scores.mean(0).round(4))
        print("wins", (scores[:, :, 2] > scores[:, :1, 2]).sum(0))
        return
    relative.check_design(args.traces)
    results = []
    for trace in args.traces:
        results.extend(pilot(trace))
    scores = np.array(results)
    print("coverage and dwell", scores[:, :, :2].mean(0))
    print("changes, hits, pairs, near, far", scores[:, :, 2:].sum(0))


if __name__ == "__main__":
    main()
