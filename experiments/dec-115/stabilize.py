"""Test median face boxes before inference, without filtering test coordinates."""

import argparse
from pathlib import Path

import compare
import crops
import depth
import drift
import extract
import jitter
import numpy as np
import offline
import paired
import stream
import yaw


def self_test():
    """Reject lost frames and prevent a median from crossing a timestamp gap."""
    times = np.arange(10) * 33.3
    boxes = np.tile([5, 5, 55, 55], (10, 1)).astype(float)
    boxes[2] += 3
    boxes[5:] += 20
    boxes[4] = np.nan
    stable = median_boxes(times, boxes)
    assert np.isnan(stable[4]).all()
    np.testing.assert_equal(stable[2], boxes[0])
    np.testing.assert_equal(stable[5], boxes[5])
    times[5:] += 100
    boxes[4] = boxes[0]
    boxes[5] += 10
    np.testing.assert_equal(median_boxes(times, boxes)[5], boxes[6])


def median_boxes(times, boxes):
    """Compute each box edge from a centered window within a tracked segment."""
    valid = np.isfinite(boxes).all(1)
    cuts = (~valid[:-1]) | (~valid[1:]) | (np.diff(times) > 80)
    result = np.full(boxes.shape, np.nan)
    for indices in np.split(np.arange(len(times)), np.flatnonzero(cuts) + 1):
        if valid[indices[0]]:
            result[indices] = np.rint(compare.fx_mod.smooth(boxes[indices], 5))
    return result


def detect(video, landmarker):
    """Extract the original boxes without retaining the images in memory."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    boxes = []
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            box, _ = stream.mesh_features(landmarker, frame)
            boxes.append(box or [np.nan] * 4)
    finally:
        capture.release()
    return np.array(boxes, dtype=float)


def run(video, pipe, landmarker):
    """Verify frame alignment and preserve the original trace for paired scoring."""
    data, _, _ = yaw.load(crops.source_trace(video))
    boxes = detect(video, landmarker)
    if len(boxes) != len(data):
        raise ValueError("Frame count changed")
    stable = median_boxes(data[:, 0], boxes)
    result = extract.process(video, pipe, landmarker, stable)
    result[:, 0] -= result[0, 0]
    np.testing.assert_allclose(result[:, 0], data[:, 0], atol=0.1)
    np.testing.assert_equal(np.isfinite(result[:, 1]), np.isfinite(data[:, 1]))
    np.savetxt(stream.head.HERE / "rec" / f"{video.stem}-stable.csv", result, delimiter=",")


def substitute(data, path):
    """Replace only the gaze angles on matching timestamps."""
    updated = data.copy()
    trace = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(trace[:, 0], data[:, 0], atol=0.1)
    updated[:, 1:3] = trace[:, 1:]
    return updated


def evaluate(video):
    """Use only the original calibration targets of each pilot."""
    data, _, events = yaw.load(crops.source_trace(video))
    updated = substitute(data, stream.head.HERE / "rec" / f"{video.stem}-stable.csv")
    for samples in (data, updated):
        score(samples, events)


def score(samples, events):
    """Reuse the frozen scoring procedures of the three pilot protocols."""
    tests = [event for event in events if event["set"] == "eval"]
    if len(events) == 108:
        for block in drift.validate(events):
            points = offline.coordinates(samples, drift.neutral(block[0]))
            print("step, P95, error, correct", jitter.metrics(samples[:, 0], points, block[1], (1728, 1084)))
            print("drift", drift.score(samples, points, block))
    elif len(tests) == 27:
        blocks, triples = depth.validate(events)
        points = offline.coordinates(samples, events[:9])
        print("step, P95, error, correct", jitter.metrics(samples[:, 0], points, tests, (1728, 1084)))
        depth.metrics(offline.fixations(samples[:, 0], samples[:, 1:3], points, 5), blocks, triples)
    else:
        _, second, early, late, triples = paired.validate(events)
        points = offline.coordinates(samples, drift.neutral(second))
        print("step, P95, error, correct", jitter.metrics(samples[:, 0], points, tests, (1728, 1084)))
        paired.score(samples, points, early, late, triples)


def main():
    """Reprocess or rescore a depth, drift or paired pilot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--score-only", action="store_true")
    parser.add_argument("video", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.video:
        parser.error("Provide a pilot video")
    if not args.score_only:
        with extract.models() as (pipe, landmarker):
            run(args.video, pipe, landmarker)
    evaluate(args.video)


if __name__ == "__main__":
    main()
