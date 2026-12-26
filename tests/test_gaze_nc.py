"""Check calibration selection, coordinate signs and missing faces without model packages."""

import numpy as np
from gaze_model import aux_vector, context_order, placement
from gaze_nc import Screen, predict_frames


class FakeModel:
    """Return one fixed point and retain the labels used for calibration."""

    def context(self, samples):
        """Keep the chosen samples to verify timing and target order."""
        self.samples = samples
        return "ready"

    def predict(self, eye, context):
        """Check that the calibrated context reaches inference."""
        assert context == "ready"
        return np.array([60.0, -30.0])


def check_geometry():
    """The eye strip is level and the calibration corners come first."""
    geometry = {"stripW": 1056, "stripH": 368, "winW": 768, "winH": 252, "dy": 0}
    corners = np.array([[800, 500], [860, 502], [940, 504], [1000, 506], [850, 650], [950, 652]], float)
    place = placement(corners, geometry)
    matrix = place["matrix"]
    projected = corners @ matrix[:, :2].T + matrix[:, 2]
    np.testing.assert_allclose(projected[3] - projected[0], [640, 0], rtol=1e-3, atol=1e-6)
    aux = aux_vector(place, corners, geometry, (1080, 1920, 3))
    assert aux.shape == (31,) and aux.dtype == np.float32
    assert np.isfinite(aux).all()
    with np.testing.assert_raises(ValueError):
        placement(np.zeros((6, 2)), geometry)


def self_test():
    """Never borrow frames across dots or use validation labels for calibration."""
    check_geometry()
    screen = Screen((1000, 500), 0.2, 600)
    angles = screen.angles(np.array([60.0, -30.0]))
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
        frames.extend([(i * 100, None if i == 4 else -1), (i * 100 + 40, None if i == 4 else i)])
    dots.append({"group": "before_reading", "from_ms": 900, "to_ms": 1000, "x_px": 0, "y_px": 0})
    frames.extend([(940, 11), (1000, None)])
    rows = predict_frames(model, frames, dots, screen)
    order = context_order(model.samples)
    assert [model.samples[i]["grid"] for i in order[:4]] == [0, 2, 6, 8]
    assert sorted(order) == list(range(8))
    assert [sample["eye"] for sample in model.samples] == [0, 1, 2, 3, 5, 6, 7, 8]
    np.testing.assert_allclose(model.samples[0]["mm"], [80, -40])
    assert len(rows) == 2 and rows[-1]["yaw"] == ""
    np.testing.assert_allclose([rows[0]["yaw"], rows[0]["pitch"]], angles)
    try:
        predict_frames(model, frames[:4] + frames[-2:], dots, screen)
    except ValueError as error:
        assert "calibration" in str(error)
    else:
        raise AssertionError("too few dots must fail")
