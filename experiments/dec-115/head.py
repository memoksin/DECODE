"""DEC-115: per-frame 3D eye position and head pose from a webcam video.

  head.py rec/video.webm [--hfov-deg 70]   writes rec/video-head.csv and prints a summary
  head.py --test                           self-check of the maths (numpy only)

Run with the dec-45 environment (MediaPipe, OpenCV):
  uv run --project experiments/dec-45 --python 3.12 python experiments/dec-115/head.py VIDEO

Eye position: iris centre pixel back-projected through a pinhole camera; depth
comes from the iris diameter in pixels. Camera coordinates in cm: x right,
y down, z forward (away from the camera). Head angles come from the MediaPipe
facial transformation matrix, same convention as experiments/dec-39/analyze.py.
"Left"/"right" eye follow dec-39: left = landmark 468 (image-left), right = 473.
Rows share t_ms with the -gaze.csv files of dec-84 (CAP_PROP_POS_MSEC minus first frame).
"""

import argparse
import csv
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEC45 = HERE.parent / "dec-45"
# Horizontal iris diameter is about 11.7 mm (+-0.5 mm) across adults; MediaPipe Iris uses it for depth.
# Ablavatski et al. (2020), "Real-time Pupil Tracking from Monocular Video for Digital Puppetry",
# arXiv:2006.11341. (Citation from memory, check before it goes into a report.)
IRIS_DIAMETER_CM = 1.17
DEFAULT_HFOV_DEG = 70.0  # guess; MacBook FaceTime camera FOV is not measured
# MediaPipe refined landmarks: iris centre first, then four ring points
# (ring order: right, top, left, bottom, so opposite pairs are 0-2 and 1-3).
LEFT_IRIS = (468, 469, 470, 471, 472)
RIGHT_IRIS = (473, 474, 475, 476, 477)
COLUMNS = (
    ["t_ms", "face"]
    + [f"{side}_eye_{axis}" for side in ("left", "right") for axis in "xyz"]
    + ["head_yaw", "head_pitch", "head_roll"]
)


def focal_length_px(width_px, hfov_deg):
    """Focal length in pixels of a pinhole camera from its horizontal field of view."""
    return (width_px / 2) / math.tan(math.radians(hfov_deg) / 2)


def iris_diameter_px(iris_points):
    """Mean diameter in pixels of an iris from (5, 2) points: centre + 4 ring points."""
    ring = np.asarray(iris_points, dtype=float)[1:]
    horizontal = np.linalg.norm(ring[0] - ring[2])
    vertical = np.linalg.norm(ring[1] - ring[3])
    return (horizontal + vertical) / 2


def iris_depth_cm(diameter_px, focal_px):
    """Distance along the optical axis (cm) at which an iris of known size spans diameter_px."""
    return focal_px * IRIS_DIAMETER_CM / diameter_px


def back_project(pixel, depth_cm, focal_px, width_px, height_px):
    """3D point (x right, y down, z forward, cm) of an image pixel at a given depth.

    The principal point is the image centre.
    """
    x_px = pixel[0] - width_px / 2
    y_px = pixel[1] - height_px / 2
    return np.array([x_px * depth_cm / focal_px, y_px * depth_cm / focal_px, depth_cm])


def eye_position_cm(iris_points, focal_px, width_px, height_px):
    """3D eye position (cm) from one iris's (5, 2) landmark pixels."""
    iris_points = np.asarray(iris_points, dtype=float)
    depth = iris_depth_cm(iris_diameter_px(iris_points), focal_px)
    return back_project(iris_points[0], depth, focal_px, width_px, height_px)


def rotation_to_angles(matrix):
    """Head (yaw, pitch, roll) in degrees from a 3x3 rotation, R = Ry(yaw) Rx(pitch) Rz(roll).

    Yaw and pitch use the same formulas as dec-39/analyze.py. Columns are
    normalised first because the MediaPipe matrix may carry a uniform scale.
    """
    rotation = np.asarray(matrix, dtype=float)[:3, :3]
    rotation = rotation / np.linalg.norm(rotation, axis=0)
    yaw = math.atan2(rotation[0, 2], rotation[2, 2])
    pitch = math.asin(-np.clip(rotation[1, 2], -1, 1))
    roll = math.atan2(rotation[1, 0], rotation[1, 1])
    return math.degrees(yaw), math.degrees(pitch), math.degrees(roll)


def row_values(points, matrix, focal_px, width_px, height_px):
    """CSV values after t_ms and face: both eyes' xyz, then yaw, pitch, roll."""
    left = eye_position_cm(points[list(LEFT_IRIS)], focal_px, width_px, height_px)
    right = eye_position_cm(points[list(RIGHT_IRIS)], focal_px, width_px, height_px)
    return [*left, *right, *rotation_to_angles(matrix)]


def read_video(video, hfov_deg):
    """Run MediaPipe FaceLandmarker on every frame; return (rows, info).

    Each row is [t_ms, face, 9 values]; values are '' when no face was found.
    """
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mediapipe_python
    from mediapipe.tasks.python import vision

    sys.path.insert(0, str(DEC45))
    import run as dec45  # only for the FACE_TASK model path

    options = vision.FaceLandmarkerOptions(
        base_options=mediapipe_python.BaseOptions(model_asset_path=str(dec45.FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)
    cap = cv2.VideoCapture(str(video))
    rows, first_time_ms, seconds = [], None, 0.0
    width = height = focal_px = 0
    while True:
        frame_ok, frame = cap.read()
        if not frame_ok:
            break
        frame_time_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
        if first_time_ms is None:
            first_time_ms = frame_time_ms
        time_ms = round(frame_time_ms - first_time_ms, 1)
        height, width = frame.shape[:2]
        focal_px = focal_length_px(width, hfov_deg)
        started = time.perf_counter()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        if result.face_landmarks:
            points = np.array([[mark.x * width, mark.y * height] for mark in result.face_landmarks[0]])
            matrix = np.array(result.facial_transformation_matrixes[0])
            values = row_values(points, matrix, focal_px, width, height)
            rows.append([time_ms, 1, *[round(value, 3) for value in values]])
        else:
            rows.append([time_ms, 0, *([""] * 9)])
        seconds += time.perf_counter() - started
    cap.release()
    if not rows:
        sys.exit(f"could not read any frame from {video}")
    info = {"width": width, "height": height, "focal_px": focal_px, "hfov_deg": hfov_deg}
    info["ms_per_frame"] = seconds * 1000 / len(rows)
    return rows, info


def summary_lines(rows):
    """Text summary: frame counts, then median and 5-95 percentile range per value."""
    with_face = [row for row in rows if row[1] == 1]
    lines = [f"frames: {len(rows)}, with face: {len(with_face)}"]
    if not with_face:
        return lines
    values = np.array([row[2:] for row in with_face], dtype=float)
    for name, column in zip(COLUMNS[2:], values.T, strict=True):
        low, median, high = np.percentile(column, [5, 50, 95])
        unit = "deg" if name.startswith("head") else "cm"
        lines.append(f"{name:14s} median {median:8.2f}  5-95%: {low:8.2f} .. {high:8.2f} {unit}")
    return lines


def run(video, hfov_deg):
    """Process one video, write <stem>-head.csv next to it and print the summary."""
    video = Path(video)
    rows, info = read_video(video, hfov_deg)
    out_path = video.with_name(video.stem + "-head.csv")
    with open(out_path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"wrote {out_path}")
    print(f"video {info['width']}x{info['height']}, hfov {info['hfov_deg']} deg, focal {info['focal_px']:.1f} px")
    print("\n".join(summary_lines(rows)))
    print(f"runtime: {info['ms_per_frame']:.1f} ms/frame (detection + maths)")


def rotation_matrix(yaw_deg, pitch_deg, roll_deg):
    """R = Ry(yaw) Rx(pitch) Rz(roll), the convention rotation_to_angles inverts."""
    yaw, pitch, roll = (math.radians(angle) for angle in (yaw_deg, pitch_deg, roll_deg))
    ry = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
    rx = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
    rz = np.array([[math.cos(roll), -math.sin(roll), 0], [math.sin(roll), math.cos(roll), 0], [0, 0, 1]])
    return ry @ rx @ rz


def project_iris(point_cm, focal_px, width_px, height_px):
    """Synthetic (5, 2) iris pixels of an eye at point_cm (pinhole projection)."""
    depth = point_cm[2]
    centre = np.array([focal_px * point_cm[0] / depth + width_px / 2, focal_px * point_cm[1] / depth + height_px / 2])
    radius = focal_px * IRIS_DIAMETER_CM / depth / 2
    ring = [[radius, 0], [0, -radius], [-radius, 0], [0, radius]]
    return np.vstack([centre, centre + np.array(ring)])


def self_test():
    """Synthetic checks of depth recovery and angle recovery."""
    width, height = 1280, 720
    focal_px = focal_length_px(width, 70)
    assert abs(focal_px - 640 / math.tan(math.radians(35))) < 1e-9
    for point in ([-3.2, 1.5, 55.0], [3.1, -2.0, 80.0], [0.0, 0.0, 40.0]):
        iris = project_iris(np.array(point), focal_px, width, height)
        found = eye_position_cm(iris, focal_px, width, height)
        error = np.linalg.norm(found - point) / np.linalg.norm(point)
        assert error < 0.01, (point, found, error)
    for angles in ((20, -10, 5), (-35, 15, -12), (0, 0, 0), (60, 30, 45)):
        found = rotation_to_angles(rotation_matrix(*angles) * 1.05)  # scaled, like MediaPipe
        assert np.allclose(found, angles, atol=1e-6), (angles, found)
    print("head.py self-check passed")


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("video", nargs="?")
    parser.add_argument("--hfov-deg", type=float, default=DEFAULT_HFOV_DEG, help="camera horizontal FOV (guess: 70)")
    parser.add_argument("--test", action="store_true", help="run the numpy-only self-check")
    args = parser.parse_args()
    if args.test:
        self_test()
    elif args.video:
        run(args.video, args.hfov_deg)
    else:
        parser.error("give a video or --test")


if __name__ == "__main__":
    main()
