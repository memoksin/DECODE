"""Measure frame and crop sensitivity separately on matched consecutive pilot frames."""

import argparse
from pathlib import Path

import crops
import extract
import numpy as np
import stream
import yaw


def self_test():
    """Distinguish a changed box from changed pixels."""
    values = [[0, 0], [3, 4], [0, 4], [3, 0]]
    np.testing.assert_equal(steps(values), [5, 4, 3])


def steps(values):
    """Compare natural, box-only and image-only changes with the original angle pair."""
    return np.linalg.norm(np.subtract(values[1:], values[0]), axis=1)


def measure(pair, reference, pipe, landmarker):
    """Verify both archived estimates before changing one factor at a time."""
    first, second = pair
    early, _ = stream.mesh_features(landmarker, first)
    late, _ = stream.mesh_features(landmarker, second)
    if not early or not late:
        raise ValueError("Incomplete face pair")
    estimates = []
    for frame, box in ((first, early), (second, late), (first, late), (second, early)):
        estimates.append(stream.face_search.gaze_from_box(pipe, frame, box)[::-1])
    np.testing.assert_allclose(estimates[:2], reference, atol=0.001)
    return steps(estimates)


def evaluate(video, pipe, landmarker):
    """Read five pairs per long target, aborting on missing or mistimed frames."""
    import cv2

    data, _, events = yaw.load(crops.source_trace(video))
    tests = [event for event in events if event["set"] == "eval"]
    indices = set(crops.sample_indices(data[:, 0], tests))
    capture = cv2.VideoCapture(str(video))
    rows = []
    previous = None
    try:
        for index in range(len(data)):
            if not capture.grab():
                raise ValueError("Early end of recording")
            if index not in indices and index - 1 not in indices:
                continue
            ok, frame = capture.retrieve()
            if not ok or abs(capture.get(cv2.CAP_PROP_POS_MSEC) - data[index, 0]) > 50:
                raise ValueError("Incorrect frame alignment")
            if index - 1 in indices:
                rows.append(measure((previous, frame), data[index - 1 : index + 1, 1:3], pipe, landmarker))
            previous = frame
    finally:
        capture.release()
    if len(rows) != len(tests) * 5:
        raise ValueError("Incomplete sample")
    print(video.stem, len(rows), "natural, box-only, image-only", np.percentile(rows, [50, 95], axis=0), flush=True)


def main():
    """Measure each requested video against its existing mesh trace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("videos", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide pilot videos")
    with extract.models() as (pipe, landmarker):
        for video in args.videos:
            evaluate(video, pipe, landmarker)


if __name__ == "__main__":
    main()
