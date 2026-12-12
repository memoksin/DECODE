"""Extract timestamped L2CS angles from EOTT videos with the DEC-115 face crop."""

import argparse
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import stream


def self_test():
    """Keep missing frames in place and preserve the legacy vertical-first order."""
    rows = [[0, np.nan, np.nan], [33, np.nan, np.nan], [66, np.nan, np.nan]]
    assign(rows, [0, 2], np.radians([12, 14]), np.radians([1, 2]))
    np.testing.assert_allclose(rows, [[0, 1, 12], [33, np.nan, np.nan], [66, 2, 14]])


def assign(rows, indices, horizontal, vertical):
    """Write only detected faces back to their original timestamp slots."""
    for index, x, y in zip(indices, np.degrees(horizontal), np.degrees(vertical), strict=True):
        rows[index][1:] = [y, x]


def crop_at(frame, landmarker, boxes, index):
    """Use a supplied offline box or the original per-frame mesh."""
    if boxes is None:
        return stream.mesh_features(landmarker, frame)[0]
    box = boxes[index]
    return tuple(box.astype(int)) if np.isfinite(box).all() else None


def process(video, pipe, landmarker, boxes=None):
    """Decode every frame and batch crops, checking the first against single-frame inference."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    rows, faces, indices = [], [], []
    reference = None
    try:
        while True:
            ok, frame = capture.read()
            if ok:
                rows.append([capture.get(cv2.CAP_PROP_POS_MSEC), np.nan, np.nan])
                box = crop_at(frame, landmarker, boxes, len(rows) - 1)
                if box:
                    if reference is None:
                        reference = stream.face_search.gaze_from_box(pipe, frame, box)
                    left, top, right, bottom = box
                    rgb = cv2.cvtColor(frame[top:bottom, left:right], cv2.COLOR_BGR2RGB)
                    faces.append(cv2.resize(rgb, (224, 224)))
                    indices.append(len(rows) - 1)
            if faces and (len(faces) == 16 or not ok):
                assign(rows, indices, *pipe.predict_gaze(np.stack(faces)))
                faces, indices = [], []
            if not ok:
                break
    finally:
        capture.release()
    result = np.array(rows)
    if not rows or np.any(np.diff(result[:, 0]) < 0):
        raise ValueError(f"Check frame timestamps in {video}")
    if reference is not None:
        first = result[np.isfinite(result[:, 1])][0]
        np.testing.assert_allclose(first[1:], reference[::-1], atol=0.01)
    return result


@contextmanager
def models():
    """Share the sequential DEC-115 model configuration between offline experiments."""
    import torch
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    pipe = stream.timing.load_pipeline("mps")
    import run as dec45

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(dec45.FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )
    with vision.FaceLandmarker.create_from_options(options) as landmarker, torch.inference_mode():
        yield pipe, landmarker


def main():
    """Run on selected local videos using the existing MPS weights."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("videos", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide EOTT videos")
    with models() as (pipe, landmarker):
        for video in args.videos:
            start = time.perf_counter()
            result = process(video, pipe, landmarker)
            elapsed = time.perf_counter() - start
            np.savetxt(video.with_suffix(".csv"), result, delimiter=",", header="ms,vertical,horizontal")
            print(video.name, len(result), np.isnan(result[:, 1]).sum(), result[-1, 0], round(elapsed, 2), flush=True)


if __name__ == "__main__":
    main()
