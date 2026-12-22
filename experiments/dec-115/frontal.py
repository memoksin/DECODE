"""Measure eye-plane image normalization separately from camera-frame direction recovery."""

import argparse
import time
from pathlib import Path

import binocular
import eyes
import head
import maps
import numpy as np
import paired
import poseprobe
import stream
import transfer
import yaw


def self_test():
    """Recover neutral crops, tilted head directions and invertible local eye axes."""
    center = np.array([100, 100])
    first, second = center - [20, 0], center + [20, 0]
    unit = np.eye(3)
    transform = sampling(first, second, unit, 200, 200)
    np.testing.assert_allclose(transform[:, :2], np.diag([1.2, 1.2]))
    np.testing.assert_allclose(transform @ [29.5, 29.5, 1], center)
    assert sampling(first, first, unit, 200, 200) is None
    assert sampling(first - 70, second - 70, unit, 200, 200) is None
    forward = np.array([0, 0, -1.0])
    turn = np.array([[0.8, 0, 0.6], [0, 1, 0], [-0.6, 0, 0.8]])
    np.testing.assert_allclose(camera(forward, unit), forward)
    np.testing.assert_allclose(camera(forward, turn), [0.6, 0, -0.8])
    np.testing.assert_allclose(camera(camera(forward, turn), turn.T), forward, atol=1e-10)
    np.testing.assert_allclose(rotation(turn * 2), turn, atol=1e-10)
    transform = sampling(first, second, turn, 200, 200)
    np.testing.assert_allclose(transform[:, :2], np.diag([1.2, 1.5]))


def rotation(matrix):
    """Project a scaled face transform onto the closest proper rotation."""
    left, _, right = np.linalg.svd(matrix[:3, :3])
    if np.linalg.det(left @ right) < 0:
        left[:, -1] *= -1
    return left @ right


def camera(vector, orientation):
    """Rotate a frontal prediction, accounting for opposite camera depth conventions."""
    signs = np.array([1, 1, -1])
    return signs * (orientation @ (signs * vector))


def sampling(first, second, orientation, width, height):
    """Map destination pixels to the source eye tangent plane under local perspective."""
    center = (first + second) / 2
    focal = head.focal_length_px(width, 68)
    x, y = (center - np.array([width, height]) / 2) / focal
    # Positive depth in the face transform points toward the camera, so scale grows with z.
    derivative = np.array([[1, 0, x], [0, -1, y]])
    axes = derivative @ orientation[:, :2] @ np.diag([1, -1])
    if np.linalg.det(axes) <= 1e-6:
        return None
    span = np.linalg.norm(np.linalg.solve(axes, second - first))
    if span < 2:
        return None
    linear = axes * (1.8 * span / 60)
    transform = np.column_stack((linear, center - linear @ [29.5, 29.5]))
    corners = np.array([[0, 0, 1], [59, 0, 1], [0, 59, 1], [59, 59, 1]]) @ transform.T
    if np.any(corners < 0) or np.any(corners > [width - 1, height - 1]):
        return None
    return transform


def crop(frame, transform):
    """Resample directly from the original BGR frame to avoid a second interpolation."""
    import cv2

    patch = cv2.warpAffine(frame, transform, (60, 60), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return np.ascontiguousarray(patch.transpose(2, 0, 1)[None], dtype=np.float32)


def predict(frame, models):
    """Return original, warped and frontal predictions with shared landmarks."""
    import cv2
    import mediapipe as mp

    landmarker, pose, gaze = models
    height, width = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.face_landmarks:
        return np.full(9, np.nan)
    points = np.array([[mark.x * width, mark.y * height] for mark in result.face_landmarks[0]])
    orientation = rotation(result.facial_transformation_matrixes[0])
    outputs = pose([eyes.tensor(frame, stream.crop(points, width, height))])
    angles = np.array([outputs[key].item() for key in ("fc_y", "fc_p", "fc_r")], dtype=np.float32)
    original = {"head_pose_angles": angles[None]}
    warped = original.copy()
    for name, first, second in (("left_eye_image", 33, 133), ("right_eye_image", 362, 263)):
        box = eyes.square(points[first], points[second], width, height)
        transform = sampling(points[first], points[second], orientation, width, height)
        if box is None or transform is None:
            return np.full(9, np.nan)
        original[name] = eyes.tensor(frame, box)
        warped[name] = crop(frame, transform)
    control = eyes.direction(gaze(original)["gaze_vector"][0])
    with_pose = eyes.direction(gaze(warped)["gaze_vector"][0])
    warped["head_pose_angles"] = np.zeros((1, 3), dtype=np.float32)
    rotated = camera(eyes.direction(gaze(warped)["gaze_vector"][0]), orientation)
    return np.r_[control, with_pose, rotated]


def process(video, times):
    """Require the same number of frames and timestamps as the archived pilot."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    rows = []
    try:
        with eyes.models(with_rotation=True) as models:
            for index, stamp in enumerate(times):
                ok, frame = capture.read()
                if not ok:
                    raise ValueError("Incomplete recording")
                clock = capture.get(cv2.CAP_PROP_POS_MSEC)
                if index == 0:
                    first = clock
                if abs(clock - first - stamp) > 0.1:
                    raise ValueError("Timestamp discrepancy")
                rows.append(predict(frame, models))
            if capture.grab():
                raise ValueError("Extra video frames")
    finally:
        capture.release()
    return np.column_stack((times, rows))


def evaluate(trace, use_cache):
    """Compare native Intel decisions and equal screen averages using L2CS intervals."""
    data, _, events = yaw.load(trace)
    _, second, early, late, triples = paired.validate(events)
    name = trace.stem.rsplit("-", 2)[0]
    video = trace.resolve().parents[2] / "dec-39" / "rec" / f"{name}.webm"
    path = trace.with_name(f"{name}-frontal.csv")
    times = data[:, 0]
    if not use_cache:
        start = time.perf_counter()
        values = process(video, times)
        print("extraction s", time.perf_counter() - start)
        np.savetxt(path, values, delimiter=",")
    rows = np.loadtxt(path, delimiter=",")
    np.testing.assert_allclose(rows[:, 0], times, atol=0.1)
    archived = np.loadtxt(trace.with_name(f"{name}-eyes.csv"), delimiter=",")
    np.testing.assert_allclose(rows[:, 1:4], archived[:, 1:], atol=1e-5)
    predictions, _ = binocular.pilot_maps(trace, data, second)
    labels = np.array([[event["fx"], event["fy"]] for event in second]) * 100
    for model, vectors in zip(("control", "warped", "rotated"), np.split(rows[:, 1:], 3, axis=1), strict=True):
        centers = transfer.medians(times, vectors[:, :2], second)
        points = maps.affine(centers, labels, vectors[:, :2])
        poseprobe.report(times, model, points, early, late)
        paired.score(np.column_stack((times, binocular.angular(vectors))), points, early, late, triples)
        combined = binocular.combine(predictions[0], points)
        poseprobe.report(times, "combined", combined, early, late)
        paired.score(data, combined, early, late, triples)


def main():
    """Run on a paired trace or score a previously saved extraction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--score-only", action="store_true")
    parser.add_argument("trace", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace:
        parser.error("Provide a paired mesh trace")
    evaluate(args.trace, args.score_only)


if __name__ == "__main__":
    main()
