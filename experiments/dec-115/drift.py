"""Compare initial and recent neutral calibrations on the same second-round targets."""

import argparse
from pathlib import Path

import anchors
import crossed
import depth
import grouping
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Check all progression boundaries and prevent round-two labels from entering round one."""
    times = np.arange(5)
    early = np.zeros((5, 2))
    late = np.full((5, 2), 120)
    blend = interpolate(times, early, late, 1, 3)
    np.testing.assert_equal(blend[:, 0], [0, 0, 60, 120, 120])
    np.testing.assert_equal(blend[:, 1], blend[:, 0])
    baseline = np.array([60, 50, 5, 5, 3, 0, 1])
    improved = baseline + [0, 3, 2, 0, 0, 1, 1]
    assert passes(baseline, improved)
    for index in (1, 3, 4, 5, 6):
        worse = improved.copy()
        worse[index] -= 1
        assert not passes(baseline, worse)
    assert not passes(baseline, improved + [0, 0, 1, 0, 0, 0, 0])
    assert not passes(baseline, improved + [0, 0, 0, 0, 0, -1, 1])
    events = [{"round": 2, "set": "calib"}] * 9
    assert neutral(events) == [{"round": 1, "set": "calib"}] * 9
    assert events[0]["round"] == 2
    trials = []
    for number in (1, 2):
        for index in range(17):
            kind = "calib" if index < 9 else "eval"
            trials.append({"round": number, "set": kind, "fx": index / 20, "fy": 0.5})
    first, second = validate(trials)
    assert len(first[1]) == len(second[1]) == 8
    for invalid in (trials[:-1], trials[:-1] + [trials[-2]], trials[:-1] + [dict(trials[-1], fx=0.99)]):
        try:
            validate(invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid trial accepted")


def neutral(events):
    """Treat the selected calibration as the initial block for the existing pose tracker."""
    return [dict(event, round=1) for event in events]


def passes(control, recent):
    """Apply the registered dwell, transition and return criteria to unrounded values."""
    _, dwell, changes, hits, pairs, near, far = recent - control
    return bool(
        dwell >= 3 and changes <= 2 and min(hits, pairs, near, far) >= 0 and min(recent[-2:]) >= 1 and near + far >= 2
    )


def positions(events):
    """Return ordered normalized positions."""
    return [(event["fx"], event["fy"]) for event in events]


def validate(events):
    """Check matched trials in the legacy standard or repeated-return protocol."""
    legacy = len(events) == 34
    size = 17 if legacy else 54
    if len(events) != 2 * size:
        raise ValueError("Incomplete paired recording")
    blocks = []
    for number in (1, 2):
        group = events[(number - 1) * size : number * size]
        calibration, tests = group[:9], group[9 : 17 if legacy else 18]
        if any(event["round"] != number for event in group):
            raise ValueError("Unexpected round")
        if any(e["set"] != "calib" for e in calibration) or any(e["set"] != "eval" for e in tests):
            raise ValueError("Invalid trial order")
        if len(set(positions(calibration + tests))) != 9 + len(tests):
            raise ValueError("Repeated test or calibration position")
        triples = [group[i : i + 3] for i in range(18, size, 3)]
        if not legacy:
            check_probes(group, triples)
        blocks.append((calibration, tests, triples))
    check_pair(blocks, legacy)
    return blocks


def check_pair(blocks, legacy):
    """Match calibration order, test locations and full probe triples across rounds."""
    first, second = blocks
    expected = positions(first[0])
    if not legacy:
        expected.reverse()
    if expected != positions(second[0]):
        raise ValueError("Wrong calibration order")
    if sorted(positions(first[1])) != sorted(positions(second[1])):
        raise ValueError("Unmatched test locations")
    if sorted(map(positions, first[2])) != sorted(map(positions, second[2])):
        raise ValueError("Unmatched probes")


def check_probes(group, triples):
    """Require neutral motion and six valid sequences per distance class."""
    if any(e["requested_cm"] != 60 or e["move"] != "still" for e in group):
        raise ValueError("Expected fixed pose")
    for triple in triples:
        if any(event["set"] != "return" for event in triple) or not depth.valid_return(triple):
            raise ValueError("Malformed probe sequence")
    if len(triples) != 12:
        raise ValueError("Malformed probe sequence")
    if sum(t[0]["kind"] == "near" for t in triples) != 6:
        raise ValueError("Unbalanced probes")


def score(data, points, block):
    """Separate long-target dwell and strict return hits."""
    _, tests, triples = block
    fixes = offline.fixations(data[:, 0], data[:, 1:3], points, 5)
    rows = [offline.measure(event, fixes) for event in tests]
    hits = {"near": 0, "far": 0}
    for triple in triples:
        hits[triple[0]["kind"]] += int(all(offline.measure(event, fixes)[-1] for event in triple))
    pairs, _ = grouping.pair_counts(tests, rows)
    return np.array([*crossed.summary(rows), pairs, hits["near"], hits["far"]])


def interpolate(times, early, late, start, end):
    """Bound the temporal weight, leaving screen positions unbounded."""
    if end <= start:
        raise ValueError("Calibration blocks overlap")
    weight = np.clip((times - start) / (end - start), 0, 1)
    return early + weight[:, None] * (late - early)


def retrospective(data, blocks):
    """Compare both direct maps on both rounds, including a future calibration for diagnosis."""
    angles = data[:, 1:3]
    predictions = []
    for calibration, _, _ in blocks:
        centers = transfer.medians(data[:, 0], angles, calibration)
        mapping = anchors.affine(centers, np.array(positions(calibration)) * 100)
        if mapping is None:
            raise ValueError("Degenerate calibration")
        points = mapping(angles, None)
        predictions.append(points)
        print(
            "direct calibration",
            calibration[0]["round"],
            "dwell %",
            [score(data, points, block)[1] for block in blocks],
        )

    first, second = blocks
    start = first[0][-1]["offset_ms"]
    end = second[0][0]["onset_ms"]
    linear = interpolate(data[:, 0], predictions[0], predictions[1], start, end)
    print("first linear", score(data, linear, first).round(4))
    print("first equal", score(data, np.mean(predictions, axis=0), first).round(4))
    print("second equal", score(data, np.mean(predictions, axis=0), second).round(4))


def evaluate(trace):
    """Measure second-round drift with no change to segmentation or scoring windows."""
    data, initial, events = yaw.load(trace)
    first, second = validate(events)
    control = offline.coordinates(data, initial)
    recent = offline.coordinates(data, neutral(second[0]))
    labels = np.array(positions(second[0])) * 100
    drift = transfer.medians(data[:, 0], control, second[0]) - labels
    print(trace.stem, "median signed calibration shift %", np.median(drift, 0).round(3))
    print("coverage %, dwell %, changes, hits, pairs, near, far")
    print("first", score(data, control, first).round(4))
    baseline = score(data, control, second)
    updated = score(data, recent, second)
    print("initial", baseline.round(4), "recent", updated.round(4))
    if second[2]:
        print("passed", passes(baseline, updated))
    retrospective(data, (first, second))
    return updated[1] - baseline[1]


def main():
    """Evaluate one drift recording or the two earlier standard pilots."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.traces or len({path.stem.rsplit("-", 2)[0] for path in args.traces}) != len(args.traces):
        parser.error("Provide one trace per session")
    deltas = [evaluate(trace) for trace in args.traces]
    print("mean dwell delta pp", np.mean(deltas))


if __name__ == "__main__":
    main()
