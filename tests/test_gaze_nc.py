"""Check calibration selection, coordinate signs and missing faces without model packages."""

from unittest.mock import Mock

import numpy as np
from gaze_model import GazeModel, aux_vector, placement
from gaze_nc import Screen, predict_frames


class FakeModel:
    """Return distinct points per crop and retain the labels used for calibration."""

    def context(self, samples):
        """Keep the chosen samples to verify timing and target order."""
        self.samples = samples
        return "ready"

    def predict(self, eye, context):
        """Check that the calibrated context reaches inference."""
        assert context == "ready"
        return {11: np.array([60.0, -30.0]), 12: np.array([-60.0, 30.0])}[eye]


def check_geometry():
    """The eye strip is level and the calibration corners come first."""
    geometry = {"stripW": 1056, "stripH": 368, "winW": 768, "winH": 252, "dy": 0}
    corners = np.array([[800, 500], [860, 502], [940, 504], [1000, 506], [850, 650], [950, 652]], float)
    place = placement(corners, geometry)
    matrix = place["matrix"]
    projected = corners @ matrix[:, :2].T + matrix[:, 2]
    np.testing.assert_allclose(projected[3] - projected[0], [640, 0], rtol=1e-3, atol=1e-6)
    np.testing.assert_allclose(projected[:4].mean(0), [385.1, 127.1], atol=1e-6)
    aux = aux_vector(place, corners, geometry, (1080, 1920, 3))
    assert aux.shape == (31,) and aux.dtype == np.float32
    assert np.isfinite(aux).all()
    # The outer landmarks span 200 horizontal and 6 vertical pixels before alignment.
    half_span = np.hypot(100, 3) * 3.2 / 768
    np.testing.assert_allclose(aux[[12, 13, 18, 19]], [-half_span, 0, half_span, 0], atol=1e-6)
    np.testing.assert_allclose(aux[29:], [np.log(3.2), np.arctan2(6, 200)], atol=1e-6)
    with np.testing.assert_raises(ValueError):
        placement(np.zeros((6, 2)), geometry)


def check_packed_context(samples):
    """Verify token and label pairing at the ONNX boundary, including the unused slot."""
    model = GazeModel.__new__(GazeModel)
    model.info = {"cal_tokens": 1, "feat_dim": 1}
    model.slots = 9
    model.frame = Mock()

    def infer(outputs, feeds):
        """Check the graph request for calibration and calibrated prediction."""
        assert feeds["img"].dtype == np.float32
        assert feeds["aux"].shape == (1, 31)
        assert set(feeds) == {"img", "aux", "ctx_k", "ctx_v", "ctx_keep", "ctx_box"}
        if outputs == ["cal"]:
            assert feeds["ctx_k"] == 3 and feeds["ctx_v"] == 4
            np.testing.assert_array_equal(feeds["ctx_keep"], np.zeros((1, 9)))
            np.testing.assert_array_equal(feeds["ctx_box"], np.zeros((1, 2, 2)))
            return [feeds["img"]]
        assert outputs == ["mm"] and feeds["ctx_k"] == 1 and feeds["ctx_v"] == 2
        np.testing.assert_array_equal(feeds["ctx_box"], np.arange(4).reshape(1, 2, 2))
        np.testing.assert_array_equal(feeds["ctx_keep"], [[1] * 8 + [0]])
        return [np.array([[21.0, -13.0]])]

    model.frame.run.side_effect = infer
    model.calibration = Mock()
    model.calibration.run.side_effect = [(3, 4, np.zeros(4)), (1, 2, np.arange(4))]
    model.empty = model._pack([], [])
    for values in model.calibration.run.call_args.args[1].values():
        assert not values.any()
    crops = [dict(s, eye=(np.array([s["eye"]]), np.zeros(31))) for s in samples]
    context = model.context(crops)
    assert model.calibration.run.call_args.args[0] == ["ctx_k", "ctx_v", "box"]
    np.testing.assert_array_equal(model.predict(crops[0]["eye"], context), [21, -13])
    model.frame.run.side_effect = None
    model.frame.run.return_value = [np.array([[np.nan, 0]])]
    with np.testing.assert_raises_regex(ValueError, "invalid point"):
        model.predict(crops[0]["eye"], context)
    feeds = model.calibration.run.call_args.args[1]
    np.testing.assert_array_equal(feeds["ctx_cal"].flatten(), [0, 2, 6, 8, 1, 7, 3, 5, 0])
    np.testing.assert_array_equal(
        feeds["ctx_mm"], [[80, -40], [-80, -40], [80, 40], [-80, 40], [0, -40], [0, 40], [80, 0], [-80, 0], [0, 0]]
    )
    np.testing.assert_array_equal(feeds["ctx_keep"], [1] * 8 + [0])
    np.testing.assert_array_equal(context["ctx_keep"], [[1] * 8 + [0]])


def self_test():
    """Never borrow frames across dots or use validation labels for calibration."""
    check_geometry()
    screen = Screen((1000, 500), 0.2, 600)
    angles = np.degrees(np.arctan([-0.1, -0.05]))
    np.testing.assert_allclose(screen.angles([60, -30]), angles)
    near = Screen((1000, 500), 0.2, 400)
    expected = np.degrees(np.arctan([-0.15, -0.075]))
    np.testing.assert_allclose(near.angles([60, -30]), expected)
    np.testing.assert_allclose(near.percent(expected[None]), [[20, 20]])
    np.testing.assert_allclose(screen.percent(angles[None]), [[20, 20]])
    model = FakeModel()
    dots = []
    frames = []
    for i in range(9):
        dots.append(
            {
                "group": "calibration",
                "from_ms": i * 100,
                "to_ms": i * 100 + 80,
                "x_px": 100 + 400 * (i % 3),
                "y_px": 50 + 200 * (i // 3),
            }
        )
        frames.extend([(i * 100, None if i == 4 else -1), (i * 100 + 40, None if i in (1, 4) else i)])
        frames.append((i * 100 + 70, None if i == 4 else -2))
    dots.append({"group": "before_reading", "from_ms": 900, "to_ms": 1000, "x_px": 0, "y_px": 0})
    post = [(940, 11), (980, 12), (1000, None)]
    frames.extend([(132, 1), (399, -3), (480, -4)])
    frames.sort()
    frames.extend(post)
    rows = predict_frames(model, frames, dots, screen)
    check_packed_context(model.samples)
    assert [sample["eye"] for sample in model.samples] == [0, 1, 2, 3, 5, 6, 7, 8]
    np.testing.assert_allclose(model.samples[0]["mm"], [80, -40])
    assert [row["t_ms"] for row in rows] == [940, 980, 1000]
    assert rows[-1]["yaw"] == rows[-1]["pitch"] == ""
    np.testing.assert_allclose([rows[0]["yaw"], rows[0]["pitch"]], angles)
    np.testing.assert_allclose([rows[1]["yaw"], rows[1]["pitch"]], -angles)
    with np.testing.assert_raises_regex(ValueError, "nine-point"):
        predict_frames(model, frames, dots[:4] + dots[5:], screen)
    with np.testing.assert_raises_regex(ValueError, "no video frames after calibration"):
        predict_frames(model, frames[: -len(post)], dots, screen)
    six = [frame for frame in frames if frame[0] < 700]
    predict_frames(model, six + post, dots, screen)
    assert len(model.samples) == 6
    five = [frame for frame in six if frame[0] < 600]
    try:
        predict_frames(model, five + post, dots, screen)
    except ValueError as error:
        assert "calibration" in str(error)
    else:
        raise AssertionError("too few dots must fail")
