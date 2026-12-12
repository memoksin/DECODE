"""Audit absolute return visits with identical fixation boundaries across gaze methods."""

import argparse
from pathlib import Path

import binocular
import crossed
import drift
import maps
import numpy as np
import offline
import relative
import transfer
import yaw

METHODS = ("face", "eyes", "warped", "face+eyes", "face+warped")


def self_test():
    """Require all three phases of a return including an off-screen middle visit."""
    events = []
    for i, x in enumerate([0.2, 0.8, 0.2]):
        events.append({"fx": x, "fy": 0.5, "use_from_ms": i * 500, "offset_ms": (i + 1) * 500})
    fixes = [(0, 500, 3), (500, 1000, None), (1000, 1500, 3)]
    result = visits(fixes, [events])
    np.testing.assert_equal(result[:4], [1, 0, 1, 0])
    fixes[1] = (500, 1000, 5)
    np.testing.assert_equal(visits(fixes, [events]), [1, 1, 1, 1, 100, 0])


def visits(fixes, triples):
    """Count first, middle and last hits, full returns, correct dwell and changes."""
    rows = []
    for group in triples:
        rows.extend(offline.measure(event, fixes) for event in group)
    hits = np.asarray(rows)[:, -1].reshape(-1, 3)
    _, dwell, changes, _ = crossed.summary(rows)
    return np.array([*hits.sum(0), hits.all(1).sum(), dwell, changes])


def predictions(data, rows, calibration):
    """Calibrate independent screen maps before computing equal averages."""
    labels = np.array(drift.positions(calibration)) * 100
    outputs = []
    for features in (data[:, 1:3], rows[:, 1:3], rows[:, 4:6]):
        centers = transfer.medians(data[:, 0], features, calibration)
        outputs.append(maps.affine(centers, labels, features))
    face, eyes, warped = outputs
    return face, eyes, warped, binocular.combine(face, eyes), binocular.combine(face, warped)


def evaluate(trace):
    """Use only L2CS angles to bound all visits and require matching cached timestamps."""
    data, _, events = yaw.load(trace)
    path = trace.with_name(trace.stem.rsplit("-", 2)[0] + "-frontal.csv")
    rows = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(rows[:, 0], data[:, 0], atol=0.1)
    for block in relative.blocks(events):
        scores = []
        for points in predictions(data, rows, block[0]):
            fixes = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
            metrics = drift.score(data, points, block)
            counts = visits(fixes, block[2])
            assert counts[3] == metrics[-2:].sum()
            scores.append(np.r_[metrics, counts])
        print(trace.stem, block[1][0]["round"], "long %, returns", np.array(scores)[:, [1, 10]].round(3).tolist())
        yield scores


def main():
    """Aggregate equally over the four blocks and compare the two mixed arms."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    relative.check_design(args.traces)
    results = []
    for trace in args.traces:
        results.extend(evaluate(trace))
    scores = np.array(results)
    for name, rows in zip(METHODS, scores.transpose(1, 0, 2), strict=True):
        print(name, "long %, return %", rows[:, [1, 11]].mean(0).round(3))
        print(
            "long changes hits pairs, near far, A B A all, probe changes",
            rows[:, [2, 3, 4, 5, 6, 7, 8, 9, 10, 12]].sum(0),
        )
    gain = scores[:, 4] - scores[:, 3]
    passed = gain[:, 10].sum() >= 4 and (gain[:, 10] > 0).sum() > 2 and gain[:, 1].mean() >= -1
    print("added returns", gain[:, 10], "passed", passed)


if __name__ == "__main__":
    main()
