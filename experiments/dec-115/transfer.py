"""Evaluate cross-session gaze regression without training on the test session's evaluation labels."""

import argparse
from collections import deque
from pathlib import Path

import anchors
import compare
import evaluate
import numpy as np
import online


def self_test():
    """Check that a later sample cannot affect a previous estimate or bridge a gap."""
    values = np.arange(8, dtype=float)[:, None]
    times = np.array([0, 33, 66, 99, 132, 165, 300, 333])
    filtered = trailing(times, values)
    np.testing.assert_allclose(filtered[:, 0], [0, 0.5, 1, 1.5, 2, 3, 6, 6.5])
    values[3] = np.nan
    assert trailing(times, values)[4, 0] == 4
    truth = np.column_stack([np.arange(12), np.arange(12) * 2])
    matrix = np.column_stack([truth, np.ones(12)])
    assert np.isfinite(ridge(matrix, truth)).all()
    initial = [{"use_from_ms": 100 * i, "offset_ms": 100 * i + 90, "fx": 0.5, "fy": 0.5} for i in range(9)]
    tracker = Personal(initial, np.zeros((14, 2)))
    row = np.ones(20)
    for index in range(9):
        assert tracker.update(index * 100, row, True, None) is None
    assert tracker.update(900, row, True, None) == (50, 50, 4)
    assert tracker.update(930, row, False, None) is None
    assert tracker.update(960, None, True, None) is None
    test_training_split()
    test_prediction_equivalence()
    changed = np.array([True, False])
    baseline = np.array([[20, 30], [60, 70]])
    other = np.array([[80, 80], [20, 20]])
    np.testing.assert_array_equal(switch(changed, baseline, other), [[80, 80], [60, 70]])


def test_prediction_equivalence():
    """Compare sequential calibration against batch replay with nonzero weights."""
    rng = np.random.default_rng(115)
    raw = rng.normal(size=(100, 20))
    raw[:, [7, 10]] += 60
    times = np.arange(len(raw)) * 30
    events = [
        {
            "use_from_ms": index * 300,
            "offset_ms": index * 300 + 300,
            "fx": (index % 3 + 1) / 4,
            "fy": (index // 3 + 1) / 4,
        }
        for index in range(9)
    ]
    weights = rng.normal(size=(14, 2))
    tracker = Personal(events, weights)
    values = features(raw)
    centers = medians(times, values, events)
    targets = np.array([[event["fx"], event["fy"]] for event in events]) * 100
    bias = np.median(targets - centers @ weights, axis=0)
    expected = trailing(times[90:], values[90:] @ weights + bias)
    for index, row in enumerate(raw):
        point = tracker.update(times[index], row, True, None)
        if index < 90:
            assert point is None
        else:
            np.testing.assert_allclose(point[:2], expected[index - 90])


def test_training_split():
    """Reject same-session fitting and calibration with no head motion."""
    item = {"name": "first", "tests": [{"round": 1}], "labels": np.zeros((25, 2)), "training": np.zeros((25, 14))}
    for bad in ([item], [item, dict(item, tests=[{"round": 4}])]):
        try:
            validate_training(bad)
        except ValueError:
            continue
        raise AssertionError("Invalid training split")
    sample = dict(item, name="second", tests=[{"round": 4}])
    validate_training([item, sample])
    assert len(subset(item, "corners")["labels"]) == 9
    item["labels"][10] = [20, 20]
    assert len(exclude_location(item, [20, 20])["labels"]) == 24


def trailing(times, values):
    """Apply a five-frame causal median, restarting after tracking loss."""
    result = np.full_like(values, np.nan, dtype=float)
    start = 0
    valid = np.isfinite(values).all(axis=1)
    for index, stamp in enumerate(times):
        if not valid[index]:
            start = index + 1
            continue
        if index and stamp - times[index - 1] > 80:
            start = index
        result[index] = np.median(values[max(start, index - 4) : index + 1], axis=0)
    return result


def ridge(matrix, truth):
    """Return regression coefficients in original units with fixed L2 penalty."""
    spread = matrix.std(axis=0)
    spread[spread < 1e-8] = 1
    normalized = matrix / spread
    gram = normalized.T @ normalized + 10 * np.eye(matrix.shape[1])
    return np.linalg.solve(gram, normalized.T @ truth) / spread[:, None]


def features(data):
    """Collect corrected ray, angles, iris, pose, eye position and lid opening."""
    angles = data[:, 1:3]
    eye = (data[:, 5:8] + data[:, 8:11]) / 2
    rays = evaluate.project(angles, eye)
    iris = (data[:, 14:16] + data[:, 17:19]) / 2
    return np.column_stack([rays, angles, iris, data[:, 11:14], eye, data[:, 16], data[:, 19]])


def medians(times, values, events):
    """Weight each target equally irrespective of the number of frames."""
    rows = []
    for event in events:
        inside = (times >= event["use_from_ms"]) & (times < event["offset_ms"])
        rows.append(np.nanmedian(values[inside], axis=0))
    return np.array(rows)


def session(video):
    """Center features on the nine initial calibration targets, ignoring later anchors."""
    events = compare.dec39.load_meta(video)["events"]
    initial = [event for event in events if event["set"] == "calib" and event["round"] == 1]
    tests = [event for event in events if event["set"] == "eval"]
    if len(initial) != 9 or initial[-1]["offset_ms"] > tests[0]["use_from_ms"]:
        raise ValueError("Nine initial targets must precede evaluation")
    directory = Path(__file__).parent / "rec"
    source = max(directory.glob(f"{video.stem}-mesh-*.csv"), key=lambda path: int(path.stem.split("-")[-1]))
    data = np.genfromtxt(source, delimiter=",", skip_header=1)
    times = data[:, 0]
    if times[-1] < tests[-1]["offset_ms"] - 100:
        raise ValueError("Incomplete recording")
    raw = features(data)
    training = medians(times, raw, initial + tests)
    center = np.median(training[:9], axis=0)
    labels = np.array([[event["fx"], event["fy"]] for event in initial + tests]) * 100 - 50
    return {
        "name": video.stem,
        "times": times,
        "raw": raw - center,
        "training": training - center,
        "labels": labels,
        "tests": tests,
        "initial": initial,
        "data": data,
    }


def validate_training(others):
    """Require distinct recordings including at least one multi-pose pilot."""
    if len({item["name"] for item in others}) != len(others):
        raise ValueError("Duplicate training session")
    if not any(has_motion(item) for item in others):
        raise ValueError("Only still pilots supplied. Include a multi-pose recording.")


def has_motion(item):
    """Identify the multi-pose protocol by its extra rounds."""
    return any(event["round"] > 2 for event in item["tests"])


def subset(item, mode):
    """Restrict past-session labels, never selecting current targets for training."""
    distance = abs(item["labels"])
    keep = (distance > 40).all(axis=1) if mode == "corners" else (distance > 40).any(axis=1)
    keep[:9] = True
    return dict(item, training=item["training"][keep], labels=item["labels"][keep])


def fit_sessions(others, columns):
    """Fit on other sessions, ignoring windows without a valid observation."""
    validate_training(others)
    matrix = np.vstack([item["training"][:, columns] for item in others])
    truth = np.vstack([item["labels"] for item in others])
    valid = np.isfinite(matrix).all(axis=1)
    return ridge(matrix[valid], truth[valid])


class Personal:
    """Adapt only the intercept with the current session's initial targets."""

    def __init__(self, initial, weights):
        """Keep initial labels and previously learned coefficients."""
        if len(initial) != 9:
            raise ValueError("Nine calibration windows required")
        self.initial = initial
        self.weights = weights
        self.samples = [[] for _ in initial]
        self.bias = None
        self.history = deque(maxlen=5)
        self.last = None

    def calibrate(self):
        """Fit one offset per axis after all initial calibration windows close."""
        if any(not samples for samples in self.samples):
            return
        centers = np.array([np.median(samples, axis=0) for samples in self.samples])
        truth = np.array([[event["fx"], event["fy"]] for event in self.initial]) * 100
        self.bias = np.median(truth - centers @ self.weights, axis=0)

    def update(self, stamp, row, changed, baseline):
        """Use the learned map only during displacement. Fall back on missing calibration."""
        if self.last is not None and stamp - self.last > 80:
            self.history.clear()
        self.last = stamp
        if row is None:
            self.history.clear()
            return baseline
        values = features(row[None])[0]
        if stamp < self.initial[-1]["offset_ms"]:
            for index, event in enumerate(self.initial):
                if event["use_from_ms"] <= stamp < event["offset_ms"]:
                    self.samples[index].append(values)
            return baseline
        if self.bias is None:
            self.calibrate()
        if self.bias is None:
            return baseline
        self.history.append(values @ self.weights + self.bias)
        if not changed:
            return baseline
        x, y = np.median(self.history, axis=0)
        return x, y, anchors.strict_cell(x, y)


def predict(others, current, columns):
    """Use only the other sessions for weights and the first nine targets for offset."""
    weights = fit_sessions(others, columns)
    initial = current["training"][:9, columns] @ weights
    bias = np.median(current["labels"][:9] - initial, axis=0)
    estimates = current["raw"][:, columns] @ weights + bias + 50
    return trailing(current["times"], estimates)


def score(current, points, name):
    """Report separate still, displaced and far target medians."""
    events = current["tests"]
    targets = current["labels"][9:] + 50
    values = medians(current["times"], points, events)
    rounds = np.array([event["round"] for event in events])
    moving = rounds > 1 if rounds.max() > 2 else np.zeros(len(events), bool)
    for label, mask in (("still", ~moving), ("moving", moving), ("far", rounds == 4)):
        if mask.any():
            anchors.report(f"{name} {label}", values[mask], targets[mask])


def baseline(current):
    """Rebuild the original online control without any later calibration."""
    tracker = online.Adaptive(current["initial"])
    points = np.full((len(current["times"]), 2), np.nan)
    flags = np.zeros(len(points), dtype=bool)
    for index, row in enumerate(current["data"]):
        valid = np.isfinite(row[1:3]).all()
        eye = (row[5:8] + row[8:11]) / 2 if valid else None
        angles = row[1:3] if valid else ("", "")
        position, flags[index] = tracker.update(row[0], *angles, eye)
        if position is not None:
            points[index] = position[:2]
    return points, flags


def switch(changed, control, learned):
    """Preserve the session-specific baseline until sustained head displacement."""
    return np.where(changed[:, None], learned, control)


def compare_switch(current, learned):
    """Check all targets as well as the first 200 ms after the settling delay."""
    control, flags = baseline(current)
    hybrid = switch(flags, control, learned)
    score(current, hybrid, "switch")
    moving = len(current["tests"]) > 16
    tests = [event for event in current["tests"] if not moving or event["round"] > 1]
    short = [dict(event, offset_ms=event["use_from_ms"] + 200) for event in tests]
    for name, points in (("control", control), ("switch", hybrid)):
        evaluate.score_group(name, tests, current["times"], points, flags)
        evaluate.score_group(name + " 200ms", short, current["times"], points, flags)


def exclude_location(item, location):
    """Remove a spatial test coordinate from all past target windows."""
    keep = ~np.isclose(item["labels"], location).all(axis=1)
    return dict(item, training=item["training"][keep], labels=item["labels"][keep])


def unseen_positions(others, current):
    """Refit once per held-out location. The label selects a fold, never a live prediction."""
    control, flags = baseline(current)
    labels = current["labels"][9:]
    estimates = np.full_like(labels, np.nan)
    for location in np.unique(labels, axis=0):
        past = [exclude_location(item, location) for item in others]
        points = switch(flags, control, predict(past, current, slice(None)))
        chosen = np.isclose(labels, location).all(axis=1)
        tests = [event for event, keep in zip(current["tests"], chosen, strict=True) if keep]
        estimates[chosen] = medians(current["times"], points, tests)
    selected = (
        np.array([event["round"] > 1 for event in current["tests"]])
        if has_motion(current)
        else np.ones(len(labels), bool)
    )
    anchors.report("held-out locations", estimates[selected], labels[selected] + 50)


def compare_training(others, current):
    """Ablate past supervision using only moving sessions."""
    if not has_motion(current):
        return
    moving = [item for item in others if has_motion(item)]
    control, flags = baseline(current)
    for mode in ("full", "corners", "edges"):
        past = moving if mode == "full" else [subset(item, mode) for item in moving]
        learned = predict(past, current, slice(None))
        points = switch(flags, control, learned)
        score(current, points, mode)
        tests = [event for event in current["tests"] if event["round"] > 1]
        evaluate.score_group(mode, tests, current["times"], points, flags)


def main():
    """Leave each supplied video out in turn. Use a single participant and camera."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", nargs="*", type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--spatial", action="store_true", help="Also hold out matching screen locations")
    parser.add_argument("--ablate", action="store_true", help="Compare training on moving sessions alone")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if len({video.stem for video in args.videos}) != len(args.videos) or len(args.videos) < 2:
        parser.error("Provide at least two distinct sessions")
    sessions = [session(video) for video in args.videos]
    for current in sessions:
        print(current["name"])
        others = [item for item in sessions if item is not current]
        if args.spatial:
            unseen_positions(others, current)
            continue
        if args.ablate:
            compare_training(others, current)
            continue
        for name, columns in (("ray", slice(0, 2)), ("all", slice(None))):
            learned = predict(others, current, columns)
            score(current, learned, name)
            if name == "all":
                compare_switch(current, learned)


if __name__ == "__main__":
    main()
