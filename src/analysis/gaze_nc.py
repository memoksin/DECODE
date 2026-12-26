"""Stream the last calibration, validation and reading windows through gaze-nc."""

import argparse
import time
from dataclasses import dataclass

import numpy as np
from gaze_model import LANDMARKS, GazeModel, cut, model_path


@dataclass(frozen=True)
class Screen:
    """Map mirrored model millimetres to visual angles for I-DT and back to page percentages."""

    page: tuple
    mm_per_px: float
    distance_mm: float

    def target(self, dot):
        """The model uses positive x to the left of the page centre."""
        point = np.array([dot["x_px"], dot["y_px"]])
        return (point - np.array(self.page) / 2) * [-1, 1] * self.mm_per_px

    def angles(self, point):
        """Visual angles relative to page centre, positive right and down."""
        return np.degrees(np.arctan(np.asarray(point) * [-1, 1] / self.distance_mm))

    def percent(self, angles):
        """Invert the angular projection without a second calibration fit."""
        millimetres = np.tan(np.radians(angles)) * self.distance_mm
        return 50 + 100 * millimetres / (np.array(self.page) * self.mm_per_px)


def eye_frames(video, geometry, keep, step):
    """Stream selected eye crops in video time, including missed detections."""
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model_path("face_landmarker.task"))),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
    )
    capture = cv2.VideoCapture(str(video))
    first = None
    last_millis = -1
    index = -1
    try:
        with vision.FaceLandmarker.create_from_options(options) as tracker:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                index += 1
                stamp = capture.get(cv2.CAP_PROP_POS_MSEC)
                first = stamp if first is None else first
                stamp = round(stamp - first, 1)
                if index % step or not keep(stamp):
                    continue
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                last_millis = max(round(stamp), last_millis + 1)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                faces = tracker.detect_for_video(image, last_millis).face_landmarks
                yield stamp, eye_crop(rgb, faces[0], geometry) if faces else None
    finally:
        capture.release()


def eye_crop(rgb, face, geometry):
    """Convert normalised landmarks to pixel coordinates."""
    height, width = rgb.shape[:2]
    points = np.array([[face[k].x * width, face[k].y * height] for k in LANDMARKS])
    return cut(rgb, points, geometry)


def select_eye(selected, dots, stamp, eye, screen):
    """Retain only the closest detected frame to the middle of each usable dot interval."""
    for grid, dot in enumerate(dots):
        if eye is None or not dot["from_ms"] <= stamp < dot["to_ms"]:
            continue
        gap = abs(stamp - (dot["from_ms"] + dot["to_ms"]) / 2)
        if grid not in selected or gap < selected[grid]["gap"]:
            selected[grid] = {"grid": grid, "gap": gap, "eye": eye, "mm": screen.target(dot)}
        return


def predict_frames(model, frames, dots, screen):
    """Use only the last calibration for context. Never use validation or reading as a label."""
    targets = [dot for dot in dots if dot["group"] == "calibration"]
    if len(targets) != 9:
        raise ValueError("gaze-nc needs a complete nine-point calibration")
    selected = {}
    context = None
    rows = []
    for stamp, eye in frames:
        if stamp < targets[-1]["to_ms"]:
            select_eye(selected, targets, stamp, eye, screen)
            continue
        if context is None:
            if len(selected) < 6:
                raise ValueError(f"face detected on only {len(selected)} calibration dots, need at least six")
            context = model.context(list(selected.values()))
            selected.clear()
        yaw, pitch = ("", "") if eye is None else screen.angles(model.predict(eye, context))
        rows.append({"t_ms": stamp, "yaw": yaw, "pitch": pitch})
    if not rows:
        raise ValueError("no video frames after calibration")
    return rows


def gaze_of(video, dots, screen, keep, step):
    """Run offline with bounded crop storage and no network or L2CS fallback."""
    started = time.perf_counter()
    folder = model_path("gaze-nc")
    if not (folder / "model.json").is_file() or not model_path("face_landmarker.task").is_file():
        raise ValueError("Missing gaze-nc or Face Landmarker weights. See src/README.md")
    model = GazeModel(folder, ["CPUExecutionProvider"], threads=4)
    frames = eye_frames(video, model.info["window"], keep, step)
    try:
        rows = predict_frames(model, frames, dots, screen)
    finally:
        frames.close()
    return rows, {"frames_analysed": len(rows), "gaze_seconds": round(time.perf_counter() - started, 2)}


if __name__ == "__main__":
    import runpy
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", required=True)
    parser.parse_args()
    checks = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tests/test_gaze_nc.py"))
    checks["self_test"]()
