"""Measure sensitivity to Intel head-pose inputs with paired calibration grids."""

import argparse
from pathlib import Path

import binocular
import eyes
import maps
import numpy as np
import paired
import transfer
import yaw


def self_test():
    """Recover a constant offset when repeated targets appear in reverse order."""
    points = np.array([[10, 10], [50, 50], [40, 55], [0, 15]])
    early = [event(10, 0), event(50, 1)]
    late = [event(50, 2), event(10, 3)]
    result = differences(np.arange(4), points, early, late)
    np.testing.assert_equal(result, [[-10, 5], [-10, 5]])


def event(x, index):
    """Build a single-sample window for a known position."""
    return {"fx": x / 100, "fy": 0.5, "use_from_ms": index, "offset_ms": index + 1}


def differences(times, values, early, late):
    """Match repeated target positions before subtracting early from late medians."""
    lookup = {(e["fx"], e["fy"]): e for e in late}
    ordered = [lookup[e["fx"], e["fy"]] for e in early]
    return transfer.medians(times, values, ordered) - transfer.medians(times, values, early)


def substitute(video, times, calibration, models):
    """Reuse identical BGR crops for the dynamic and fixed head-pose estimates."""
    import cv2

    landmarker, pose, gaze = models
    capture = cv2.VideoCapture(str(video))
    observations = []
    try:
        for index, stamp in enumerate(times):
            ok, frame = capture.read()
            if not ok:
                raise ValueError("Incomplete recording")
            clock = capture.get(cv2.CAP_PROP_POS_MSEC)
            if index == 0:
                first = clock
            if abs(clock - first - stamp) > 0.1:
                raise ValueError("Timestamp discrepancy")
            inputs = eyes.observations(frame, landmarker, pose)
            if inputs is None:
                raise ValueError("Paired diagnostic requires tracked frames")
            observations.append(inputs)
    finally:
        capture.release()
    angles = np.vstack([row["head_pose_angles"] for row in observations])
    center = np.median(transfer.medians(times, angles, calibration), axis=0)
    print("reference yaw pitch roll", center)
    fixed = []
    dynamic = []
    for row in observations:
        dynamic.append(eyes.direction(gaze(row)["gaze_vector"][0]))
        row["head_pose_angles"] = center[None]
        fixed.append(eyes.direction(gaze(row)["gaze_vector"][0]))
    return angles, np.array(dynamic), np.array(fixed)


def report(times, name, values, early, late):
    """Print signed shift, median magnitude and directional consistency."""
    delta = differences(times, values, early, late)
    print(name, "shift", np.median(delta, 0), "absolute", np.median(abs(delta), 0), "positive", (delta > 0).sum(0))


def analyze(trace):
    """Verify the original vectors and isolate the effect of replacing pose."""
    data, _, events = yaw.load(trace)
    _, second, early, late, triples = paired.validate(events)
    name = trace.stem.rsplit("-", 2)[0]
    video = trace.resolve().parents[2] / "dec-39" / "rec" / f"{name}.webm"
    times = data[:, 0]
    with eyes.models() as models:
        angles, dynamic, fixed = substitute(video, times, second, models)
    archived = np.loadtxt(trace.with_name(f"{name}-eyes.csv"), delimiter=",")
    np.testing.assert_allclose(dynamic, archived[:, 1:], atol=1e-5)
    predictions, _ = binocular.pilot_maps(trace, data, second)
    labels = np.array([[event["fx"], event["fy"]] for event in second]) * 100
    centers = transfer.medians(times, fixed[:, :2], second)
    alternative = maps.affine(centers, labels, fixed[:, :2])
    report(times, "head", angles, early, late)
    report(times, "face", predictions[0], early, late)
    report(times, "dynamic", predictions[1], early, late)
    report(times, "combined", binocular.combine(*predictions), early, late)
    report(times, "fixed", alternative, early, late)
    paired.score(np.column_stack((times, binocular.angular(fixed))), alternative, early, late, triples)


def main():
    """Run on a fully observed paired pilot with archived Intel estimates."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace:
        parser.error("Provide the mesh trace")
    analyze(args.trace)


if __name__ == "__main__":
    main()
