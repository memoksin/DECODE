"""Compare face and binocular estimates while keeping test references out of calibration."""

import argparse
import json
from pathlib import Path

import anchors
import eott
import jitter
import maps
import numpy as np
import paired
import transfer
import yaw


def self_test():
    """Recover offset labels, retain clicks on reference loss and check gaze angle order."""
    points = np.array([[10, 30], [-20, 50], [30, 70]], float)
    other = np.array([[20, 30], [-10, 60], [np.nan, np.nan]])
    np.testing.assert_equal(combine(points, other), [[15, 30], [-15, 55], [np.nan, np.nan]])
    grid = np.indices((3, 3)).reshape(2, -1).T * 30 + 15
    times = np.arange(9) * 500
    clicks = [(stamp + 100, point) for stamp, point in zip(times, grid, strict=True)]
    data = np.column_stack((times, grid))
    truth = grid + 2.0
    mapping, count = reference_map(data, clicks, truth)
    assert count == 9
    np.testing.assert_allclose(mapping(grid, None), truth)
    mapping, count = reference_map(data, clicks, truth * np.nan)
    assert count == 0
    np.testing.assert_allclose(mapping(grid, None), grid)
    angles = angular(np.array([[0, 0, -1], [1, 0, -1], [0, -1, -1]]))
    np.testing.assert_allclose(angles, [[0, 0], [0, 45], [-45, 0]])


def combine(face, eyes):
    """Average two calibrated estimates without clamping or replacing missing values."""
    return (face + eyes) / 2


def reference_map(data, clicks, truth):
    """Replace only the initial click labels when concurrent valid eye tracking exists."""
    centers, labels = [], []
    count = 0
    valid = jitter.cells(truth) >= 0
    for stamp, target in clicks:
        mask = (data[:, 0] >= stamp - 200) & (data[:, 0] < stamp) & np.isfinite(data[:, 1:]).all(1)
        if not mask.any():
            raise ValueError("Missing pre-click frames")
        centers.append(np.median(data[mask, 1:], 0))
        if (mask & valid).any():
            target = np.median(truth[mask & valid], axis=0)
            count += 1
        labels.append(target)
    mapping = anchors.affine(np.array(centers), np.array(labels))
    if mapping is None:
        raise ValueError("Degenerate calibration")
    return mapping, count


def angular(vectors):
    """Convert the negative-z frontal direction to vertical-first degrees for I-DT."""
    x, y, depth = vectors.T
    return np.degrees(np.column_stack([np.arctan2(y, np.hypot(x, depth)), np.arctan2(x, -depth)]))


def traces(folder, name):
    """Check that the eye and face models saw every timestamp before grouping duplicates."""
    face = np.loadtxt(folder / f"{name}.csv", delimiter=",")
    eyes = np.loadtxt(folder.parent / f"{name}-eyes.csv", delimiter=",")
    np.testing.assert_allclose(face[:, 0], eyes[:, 0], atol=0.01)
    return eott.collapse(face), eott.collapse(eyes[:, :3])


def fit(folder, person, events, size):
    """Fit all three maps on the first task without reading final reference samples."""
    face, eyes = traces(folder, f"{person}-start")
    clicks = eott.last_clicks(face, events, size, True)
    stop = eott.recording(events, "stop")
    samples = eott.reference(folder / f"{person}-tobii.txt", eott.recording(events, "start"), stop)
    truth = eott.match(face[:, 0] + (stop - face[-1, 0]), samples)
    diagnostic, count = reference_map(face, clicks, truth)
    return eott.calibration(face, events, size, True), diagnostic, eott.calibration(eyes, events, size, True), count


def evaluate(folder, person):
    """Score paired screen estimates against identical reference samples for both clocks."""
    size = (1440, 900) if person in eott.LAPTOP else (1920, 1200)
    events = json.loads((folder / f"{person}-events.json").read_text())
    initial = [e for e in events if e.get("webpage") == "/study/dot_test.htm"]
    final = [e for e in events if e.get("webpage") == "/study/dot_test_final.htm"]
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    direct, diagnostic, binocular, count = fit(folder, person, initial, size)
    face, eyes = traces(folder, f"{person}-final")
    times = face[:, 0]
    control = direct(face[:, 1:], None)
    alternative = binocular(eyes[:, 1:], None)
    estimates = [control, diagnostic(face[:, 1:], None), alternative, combine(control, alternative)]
    predictions = [jitter.stabilize(times, points, points)[0] for points in estimates]
    samples = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    scores = []
    for offset in (stop - times[-1], start):
        truth = eott.match(times + offset, samples)
        rows = np.array([eott.score(times, points, truth, size) for points in predictions])
        rows[:, 3] *= 100 / np.linalg.norm(size)
        scores.append(rows)
    print(person, count, "hits", scores[0][:, 2].round(2), "errors", scores[0][:, 3].round(2), flush=True)
    return np.array(scores)


def pilot_maps(trace, data, second):
    """Return both unfiltered screen maps and eye angles using only second-grid labels."""
    path = trace.with_name(trace.stem.rsplit("-", 2)[0] + "-eyes.csv")
    eyes = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(eyes[:, 0] - eyes[0, 0], data[:, 0], atol=0.1)
    labels = np.array([[event["fx"], event["fy"]] for event in second]) * 100
    estimates = []
    for features in (data[:, 1:3], eyes[:, 1:3]):
        centers = transfer.medians(data[:, 0], features, second)
        estimates.append(maps.affine(centers, labels, features))
    return estimates, angular(eyes[:, 1:])


def pilot(trace):
    """Evaluate native fixation intervals with the same second grid in the paired pilot."""
    data, _, events = yaw.load(trace)
    _, second, early, late, triples = paired.validate(events)
    estimates, eye_angles = pilot_maps(trace, data, second)
    paired.score(data, estimates[0], early, late, triples)
    paired.score(np.column_stack((data[:, 0], eye_angles)), estimates[1], early, late, triples)
    print("equal screen average with L2CS fixation bounds")
    paired.score(data, combine(*estimates), early, late, triples)


def main():
    """Report each developer session separately and weight participants equally."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--pilot", type=Path)
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.pilot:
        return pilot(args.pilot)
    if not args.folder:
        parser.error("Provide an EOTT directory or --pilot")
    results = []
    for person in eott.DEVELOPMENT + eott.TEST:
        try:
            results.append(evaluate(args.folder, person))
        except ValueError as error:
            print(person, "unscored", error)
    if not results:
        raise ValueError("No complete sessions")
    scores = np.array(results)
    print("reference %, coverage %, agreement %, error % diagonal, step P95 px")
    print(scores.mean(0).round(3))
    print("improved", len(scores), (scores[:, 0, :, 2] > scores[:, 0, :1, 2]).sum(0))


if __name__ == "__main__":
    main()
