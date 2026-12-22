"""Test whether short-term binocular changes improve an absolute face-based map."""

import argparse
from pathlib import Path

import binocular
import depth
import drift
import frontal
import maps
import numpy as np
import paired
import transfer
import yaw


def self_test():
    """Recover a brief shift, suppress constant bias and never bridge invalid segments."""
    times = np.arange(120) * 1000 / 30
    face = np.full((120, 2), 50.0)
    eyes = face + [20, -30]
    eyes[40:44, 0] += 40
    expected = face.copy()
    expected[40:44, 0] += 20
    np.testing.assert_allclose(relative(times, face, eyes), expected)
    eyes[60:] = 110
    eyes[59] = np.nan
    expected[59] = np.nan
    np.testing.assert_allclose(relative(times, face, eyes), expected)
    eyes[59] = [70, 20]
    times[60:] += 100
    expected[59] = [50, 50]
    np.testing.assert_allclose(relative(times, face, eyes), expected)
    baseline = np.tile([90, 60, 3, 5, 2, 0, 0], (4, 1))
    changed = baseline.copy()
    changed[:2, 5:] += 1
    assert passes(baseline, changed)
    changed[0, 1] -= 4
    assert not passes(baseline, changed)
    changed[0, 1] += 4
    changed[0, 3] -= 1
    assert not passes(baseline, changed)


def relative(times, face, eyes):
    """Retain the face baseline and remove slow disagreement before averaging."""
    delta = eyes - face
    valid = np.isfinite(delta).all(1)
    cuts = (~valid[:-1]) | (~valid[1:]) | (np.diff(times) > 80)
    corrected = np.full(delta.shape, np.nan)
    for indices in np.split(np.arange(len(times)), np.flatnonzero(cuts) + 1):
        if not valid[indices[0]]:
            continue
        stamps = times[indices]
        start = np.searchsorted(stamps, stamps - 1000)
        end = np.searchsorted(stamps, stamps + 1000, side="right")
        for i, index in enumerate(indices):
            bias = np.median(delta[indices[start[i] : end[i]]], axis=0)
            corrected[index] = face[index] + (delta[index] - bias) / 2
    return corrected


def passes(control, proposed):
    """Compare four paired blocks without pooling frames across sessions."""
    delta = proposed - control
    total = delta.sum(axis=0)
    return bool(
        delta[:, 1].mean() >= -1
        and delta[:, 1].min() >= -3
        and np.all(total[3:] >= 0)
        and total[5:].sum() >= 3
        and np.sum(delta[:, 5:].sum(axis=1) > 0) >= 2
    )


def blocks(events):
    """Select all 60 cm evaluations with their preceding calibration and return labels."""
    if len(events) == 108:
        return drift.validate(events)
    if events[9]["set"] == "calib":
        _, second, early, late, triples = paired.validate(events)
        return [(second, early + late, triples)]
    distances, triples = depth.validate(events)
    return [(events[:9], distances[60], triples)]


def variants(data, vectors, calibration):
    """Use only the calibration labels and frame observations for the three estimates."""
    times = data[:, 0]
    labels = np.array(drift.positions(calibration)) * 100
    outputs = []
    for features in (data[:, 1:3], vectors):
        centers = transfer.medians(times, features, calibration)
        outputs.append(maps.affine(centers, labels, features))
    face, eyes = outputs
    return face, binocular.combine(face, eyes), relative(times, face, eyes)


def evaluate(trace, use_cache):
    """Reconstruct calibrated maps on full traces before scoring any test window."""
    data, _, events = yaw.load(trace)
    name = trace.stem.rsplit("-", 2)[0]
    path = trace.with_name(f"{name}-frontal.csv")
    if not use_cache:
        video = trace.resolve().parents[2] / "dec-39" / "rec" / f"{name}.webm"
        np.savetxt(path, frontal.process(video, data[:, 0]), delimiter=",")
    rows = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(rows[:, 0], data[:, 0], atol=0.1)
    # Three unit vectors follow the timestamp. Only the image-warped arm is under test.
    vectors = rows[:, 4:6]
    for block in blocks(events):
        estimates = variants(data, vectors, block[0])
        scores = np.array([drift.score(data, points, block) for points in estimates])
        print(name, block[1][0]["round"], scores.round(4).tolist())
        yield scores


def check_design(traces):
    """Require one complete session per protocol without duplicate recordings."""
    if len(traces) != 3 or len({path.stem.rsplit("-", 2)[0] for path in traces}) != 3:
        raise ValueError("Provide one trace for each of the three protocols")
    designs = []
    for trace in traces:
        _, _, events = yaw.load(trace)
        groups = blocks(events)
        designs.append([len(group[1]) for group in groups])
    if sorted(designs) != [[9], [9, 9], [18]]:
        raise ValueError("Expected depth, drift and paired once each")


def main():
    """Require one depth, one drift and one paired recording for the decision."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--score-only", action="store_true")
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    check_design(args.traces)
    results = []
    for trace in args.traces:
        results.extend(evaluate(trace, args.score_only))
    scores = np.asarray(results)
    if scores.shape != (4, 3, 7):
        raise ValueError("Expected four evaluation blocks")
    print("coverage and dwell", scores[:, :, :2].mean(0))
    print("changes, hits, pairs, near, far", scores[:, :, 2:].sum(0))
    for index in (1, 2):
        print("arm", index, "passed", passes(scores[:, 0], scores[:, index]))


if __name__ == "__main__":
    main()
