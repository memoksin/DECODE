"""Extract Intel binocular gaze directions using MediaPipe eye corners and Intel head pose."""

import argparse
import time
from contextlib import contextmanager
from pathlib import Path

import head
import numpy as np
import stream


def self_test():
    """Check centered square crops, invalid landmarks and unit directions."""
    assert square([30, 40], [50, 40], 80, 80) == (22, 22, 58, 58)
    assert square([0, 0], [10, 0], 80, 80) is None
    assert square([10, 10], [10, 10], 80, 80) is None
    np.testing.assert_allclose(direction([3, 0, 4]), [0.6, 0, 0.8])
    assert np.isnan(direction([0, 0, 0])).all()


def square(first, second, width, height):
    """Use the Open Model Zoo demo's 1.8 eye-width square without edge padding."""
    side = int(1.8 * np.linalg.norm(np.subtract(first, second)))
    x, y = np.rint((np.add(first, second) - side) / 2).astype(int)
    if side < 2 or x < 0 or y < 0 or x + side > width or y + side > height:
        return None
    return x, y, x + side, y + side


def direction(vector):
    """Return a unit gaze vector or an explicit missing observation."""
    length = np.linalg.norm(vector)
    return np.asarray(vector) / length if length > 0 else np.full(3, np.nan)


def tensor(frame, box):
    """Resize the BGR crop to the two Intel networks' common input shape."""
    import cv2

    left, top, right, bottom = box
    image = cv2.resize(frame[top:bottom, left:right], (60, 60))
    return np.ascontiguousarray(image.transpose(2, 0, 1)[None], dtype=np.float32)


def observations(frame, landmarker, pose):
    """Use image-left and image-right eye corners, keeping roll in the head input."""
    import cv2
    import mediapipe as mp

    height, width = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.face_landmarks:
        return None
    points = np.array([[mark.x * width, mark.y * height] for mark in result.face_landmarks[0]])
    left = square(points[33], points[133], width, height)
    right = square(points[362], points[263], width, height)
    if left is None or right is None:
        return None
    outputs = pose([tensor(frame, stream.crop(points, width, height))])
    angles = np.array([outputs[key].item() for key in ("fc_y", "fc_p", "fc_r")], dtype=np.float32)
    return {
        "left_eye_image": tensor(frame, left),
        "right_eye_image": tensor(frame, right),
        "head_pose_angles": angles[None],
    }


def predict(frame, landmarker, pose, gaze):
    """Apply the original instant head pose and paired eye crops."""
    inputs = observations(frame, landmarker, pose)
    if inputs is None:
        return np.full(3, np.nan)
    return direction(gaze(inputs)["gaze_vector"][0])


def process(video, landmarker, pose, gaze):
    """Preserve duplicate timestamps for the same downstream policy as L2CS."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    rows = []
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            stamp = capture.get(cv2.CAP_PROP_POS_MSEC)
            rows.append([stamp, *predict(frame, landmarker, pose, gaze)])
    finally:
        capture.release()
    data = np.asarray(rows)
    if not rows or np.any(np.diff(data[:, 0]) < 0):
        raise ValueError(f"Bad video timeline in {video}")
    return data


@contextmanager
def models(with_rotation=False):
    """Load the face landmarker and both Intel networks for local CPU inference."""
    import openvino as ov
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    core = ov.Core()
    config = {"INFERENCE_NUM_THREADS": 2}
    folder = head.HERE / "models"
    pose = core.compile_model(str(folder / "head-pose-estimation-adas-0001.xml"), "CPU", config)
    gaze = core.compile_model(str(folder / "gaze-estimation-adas-0002.xml"), "CPU", config)
    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(head.DEC45 / "models" / "face_landmarker.task")),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=with_rotation,
    )
    with vision.FaceLandmarker.create_from_options(options) as landmarker:
        yield landmarker, pose, gaze


def run(videos):
    """Process selected videos without reloading the models."""
    with models() as (landmarker, pose, gaze):
        for video in videos:
            start = time.perf_counter()
            data = process(video, landmarker, pose, gaze)
            elapsed = time.perf_counter() - start
            output = head.HERE / "rec" / f"{video.stem}-eyes.csv"
            np.savetxt(output, data, delimiter=",", header="ms,x,y,z")
            print(video.stem, len(data), np.isnan(data[:, 1]).sum(), round(elapsed, 2), flush=True)


def main():
    """Process selected videos or run the portable numerical checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("videos", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos:
        parser.error("Provide EOTT or paired videos")
    run(args.videos)


if __name__ == "__main__":
    main()
