"""Run a synthetic session through the real pipeline with stand-ins for native dependencies."""

import csv
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import analyze_session
import gaze_model
import numpy as np


def native_modules():
    """Feed timestamped frames with six known face landmarks and one missed detection."""
    modules = {
        name: MagicMock() for name in ("cv2", "mediapipe", "mediapipe.tasks", "mediapipe.tasks.python", "onnxruntime")
    }
    cv2 = modules["cv2"]
    capture = cv2.VideoCapture.return_value

    def decode():
        """Encode the frame index across the red and green channels of a BGR frame."""
        index = capture.read.call_count - 1
        if index == 380:
            return False, None
        pixel = np.array([12, index % 2, index // 2], np.uint8)
        return True, np.broadcast_to(pixel, (480, 640, 3))

    capture.read.side_effect = decode

    def timestamp(prop):
        """Use decoder time in milliseconds, including its nonzero origin."""
        assert prop is cv2.CAP_PROP_POS_MSEC
        return 500 + 50 * (capture.read.call_count - 1)

    capture.get.side_effect = timestamp

    def convert(source, code):
        """Require BGR input from the decoder and RGB conversion."""
        assert code is cv2.COLOR_BGR2RGB and source[0, 0, 0] == 12
        return source[:, :, ::-1]

    def warp(source, matrix, size, flags, **options):
        """The known level eyes span 200 pixels around (320,180) before alignment."""
        assert source[0, 0, 2] == 12 and size == (768, 252)
        assert flags is cv2.INTER_CUBIC and options["borderMode"] is cv2.BORDER_CONSTANT
        np.testing.assert_allclose(matrix, [[3.2, 0, -638.9], [0, 3.2, -448.9]], atol=1e-5)
        pixel = source[0, 0].copy()
        pixel[2] = 77
        return np.broadcast_to(pixel, (252, 768, 3))

    cv2.cvtColor.side_effect = convert
    cv2.warpAffine.side_effect = warp
    modules["mediapipe"].Image.side_effect = lambda image_format, data: (image_format, data)
    vision = modules["mediapipe.tasks.python"].vision
    tracker = vision.FaceLandmarker.create_from_options.return_value.__enter__.return_value
    face = {
        k: SimpleNamespace(x=x / 640, y=y / 480)
        for k, (x, y) in zip(
            [33, 133, 362, 263, 61, 291],
            [(220, 180), (260, 180), (380, 180), (420, 180), (270, 320), (370, 320)],
            strict=True,
        )
    }

    def detect(image, stamp):
        """Miss one frame during reading."""
        assert image[0] is modules["mediapipe"].ImageFormat.SRGB
        np.testing.assert_array_equal(image[1][0, 0], [stamp // 100, 0, 12])
        return SimpleNamespace(face_landmarks=[] if stamp == 13500 else [face])

    tracker.detect_for_video.side_effect = detect
    return modules, tracker


def sessions(path, options, providers):
    """Provide deterministic calibration and off-centre predictions."""
    assert providers == ["CPUExecutionProvider"]
    if Path(path).name == "kv.onnx":
        return SimpleNamespace(run=pack)
    assert Path(path).name == "frame.onnx"
    return SimpleNamespace(run=infer)


def pack(outputs, feeds):
    """Encode the number of usable calibration frames into the returned keys."""
    assert outputs == ["ctx_k", "ctx_v", "box"]
    if feeds["ctx_keep"].any():
        # Earlier of two equidistant frames at 700 and 800 ms in each target interval.
        order = np.array([0, 2, 6, 8, 4, 1, 3, 5, 7])
        np.testing.assert_array_equal(feeds["ctx_cal"].flatten(), 10 * order + 7)
        labels = np.column_stack(((1 - order % 3) * 400, (order // 3 - 1) * 200))
        np.testing.assert_allclose(feeds["ctx_mm"], labels * 15.6 * 25.4 / np.hypot(1000, 500), rtol=1e-6)
    return feeds["ctx_keep"].sum(), 2, np.zeros(4)


def infer(outputs, feeds):
    """Only allow prediction once all nine calibration tokens have reached the graph."""
    image = feeds["img"]
    assert image.shape == (1, 252, 768, 3) and image.dtype == np.float32
    np.testing.assert_array_equal(image[0, 0, 0, 1:], [0, 77])
    assert np.isfinite(feeds["aux"]).all() and feeds["aux"].shape == (1, 31)
    np.testing.assert_allclose(feeds["aux"][0, [12, 18, 29]], [-320 / 768, 320 / 768, np.log(3.2)], atol=1e-6)
    if outputs == ["cal"]:
        assert feeds["ctx_k"] == 0
        return [feeds["img"][:, :1, 0, 0]]
    assert outputs == ["mm"] and feeds["ctx_k"] == 9
    stamp = feeds["img"][0, 0, 0, 0] * 100
    return [np.array([[100.0, -50.0]]) if stamp < 14000 else np.array([[-100.0, 50.0]])]


def check_video(recording):
    """Exercise video decoding, tracking, inference, I-DT, cache and report generation."""
    check_missing_assets()
    modules, tracker = native_modules()
    modules["onnxruntime"].InferenceSession.side_effect = sessions
    with tempfile.TemporaryDirectory() as folder, patch.dict(sys.modules, modules), redirect_stdout(io.StringIO()):
        root = Path(folder)
        video = root / "demo.webm"
        video.with_suffix(".json").write_text(json.dumps(recording), encoding="utf-8")
        (root / "face_landmarker.task").touch()
        (root / "gaze-nc").mkdir()
        info = {
            "K": 9,
            "cal_tokens": 1,
            "feat_dim": 1,
            "files": {"fp32": {"file": "frame.onnx"}},
            "kv_files": {"fp32": {"file": "kv.onnx"}},
            "window": {"stripW": 1056, "stripH": 368, "winW": 768, "winH": 252, "dy": 0},
        }
        (root / "gaze-nc/model.json").write_text(json.dumps(info), encoding="utf-8")
        with (
            patch.object(gaze_model, "MODELS", root),
            patch("sys.argv", ["analyze_session.py", str(video), "--step", "2"]),
        ):
            analyze_session.main()
        modules["cv2"].VideoCapture.return_value.release.assert_called_once()
        expected = set(range(13000, 15001, 100))
        for second in [*range(13), *range(15, 19)]:
            expected.update(range(1000 * second + 500, 1000 * second + 1001, 100))
        expected.discard(19000)
        assert [call.args[1] for call in tracker.detect_for_video.call_args_list] == sorted(expected)
        data = json.loads((root / "demo-result.json").read_text(encoding="utf-8"))
        assert data["gaze_model"] == "gaze-nc" and data["sequence"] == "AI"
        # Reading includes both endpoints at 100 ms intervals from 13000 through 15000.
        assert data["reading_frames"] == 21 and data["reading_frames_with_face"] == 20, data
        assert (root / "demo-report.html").is_file() and (root / "demo-gaze-nc.csv").is_file()

        with (root / "demo-gaze-nc.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        assert [float(row["t_ms"]) for row in rows] == sorted(t for t in expected if t >= 9000)
        reading = [row for row in rows if 13000 <= float(row["t_ms"]) <= 15000]
        assert [float(row["t_ms"]) for row in reading] == list(range(13000, 15001, 100))
        assert reading[5]["yaw"] == reading[5]["pitch"] == ""
        for index, sign in [(0, -1), (-1, 1)]:
            angles = [float(reading[index][axis]) for axis in ("yaw", "pitch")]
            np.testing.assert_allclose(angles, sign * np.degrees(np.arctan([100 / 600, 50 / 600])))


def check_missing_assets():
    """Neither missing asset may trigger inference or a fallback to L2CS."""
    with tempfile.TemporaryDirectory() as folder, patch.object(analyze_session.gaze_nc, "GazeModel") as model:
        for missing in ("gaze-nc/model.json", "face_landmarker.task"):
            root = Path(folder) / Path(missing).stem
            (root / "gaze-nc").mkdir(parents=True)
            for name in ("gaze-nc/model.json", "face_landmarker.task"):
                if name != missing:
                    (root / name).touch()
            with (
                patch.object(gaze_model, "MODELS", root),
                patch.object(gaze_model, "PILOT_MODELS", root / "pilot"),
                np.testing.assert_raises_regex(ValueError, "Missing gaze-nc or Face Landmarker"),
            ):
                analyze_session.gaze_nc.gaze_of(root / "missing.webm", [], None, None, 1)
        model.assert_not_called()
        local = Path(folder) / "local"
        pilot = Path(folder) / "pilot"
        for directory in (pilot, local):
            (directory / "gaze-nc").mkdir(parents=True)
            (directory / "face_landmarker.task").touch()
            with patch.object(gaze_model, "MODELS", local), patch.object(gaze_model, "PILOT_MODELS", pilot):
                assert gaze_model.model_path("gaze-nc") == directory / "gaze-nc"
                assert gaze_model.model_path("face_landmarker.task") == directory / "face_landmarker.task"
