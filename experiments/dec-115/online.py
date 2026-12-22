"""Causal calibration and screen mapping for sequential DEC-115 replay."""

import argparse
from collections import deque

import anchors
import compare
import numpy as np


def self_test():
    """Check time order, selective calibration, target separation, and history reset."""
    monitor = PoseMonitor()
    for stamp in range(0, 600, 15):
        assert not monitor.update(stamp, [0, 0, 60], True)
    assert not monitor.update(600, [6, 0, 60], False)
    for stamp in range(630, 1200, 30):
        changed = monitor.update(stamp, [6, 0, 60], False)
    assert changed
    assert not monitor.update(1300, [6, 0, 60], False)
    events = []
    samples = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for index, (x, y) in enumerate(samples):
        events.append(
            {
                "round": 2,
                "set": "anchor",
                "use_from_ms": index * 100,
                "offset_ms": index * 100 + 80,
                "fx": 0.1 + 0.8 * x,
                "fy": 0.1 + 0.8 * y,
            }
        )
    tracker = Tracker(events)
    for index, (x, y) in enumerate(samples):
        assert tracker.update(index * 100, x, y) is None
        tracker.update(index * 100 + 33, x, y)
        tracker.update(index * 100 + 66, x, y)
    assert tracker.update(401, 0.5, 0.5) is not None
    assert tracker.update(440, "", "") is None
    assert tracker.update(473, 0.5, 0.5)[2] == 4
    assert tracker.update(600, 2, 2)[2] is None
    adaptive = Adaptive(events)
    assert adaptive.update(0, 0, 0, [0, 0, 60]) == (None, False)
    assert adaptive.update(30, "", "", None) == (None, False)
    check_calibration_switch()


def check_calibration_switch():
    """Simulate a head shift, then a second calibration, without any evaluation labels."""
    windows = []
    samples = []
    for pose, grid in ((1, [0.1, 0.5, 0.9]), (2, [0.1, 0.9])):
        for y in grid:
            for x in grid:
                start = len(samples) * 30
                windows.append(
                    {
                        "round": pose,
                        "set": "calib" if pose == 1 else "anchor",
                        "use_from_ms": start,
                        "offset_ms": start + 300,
                        "fx": x,
                        "fy": y,
                    }
                )
                eye = [0, 0, 60] if pose == 1 else [6, 0, 60]
                samples.extend([(10 * (y - 0.5), 10 * (x - 0.5) + eye[0], eye)] * 10)
        samples.extend([(0, 6, [6, 0, 60])] * 25)
    tracker = Adaptive(windows)
    for index, (yaw, pitch, eye) in enumerate(samples):
        position, changed = tracker.update(index * 30, yaw, pitch, eye)
        if index == 114:
            assert changed and position is not None
            assert position[2] == 4
        if index == 120:
            assert position is None
    assert changed and position[2] == 4
    np.testing.assert_allclose(position[:2], [50, 50], atol=1e-8)


class PoseMonitor:
    """Flag sustained displacement from the initial calibration, without changing labels."""

    def __init__(self):
        """Start without an eye position reference."""
        self.samples = []
        self.origin = None
        self.last = None
        self.since = None

    def update(self, stamp, eye, calibrating):
        """Flag >3 cm lateral shift or >15% depth change for at least 500 ms."""
        if self.last is not None and stamp - self.last > 80:
            self.since = None
        self.last = stamp
        if eye is None or not np.isfinite(eye).all():
            self.since = None
            return False
        if calibrating:
            self.samples.append(eye)
            self.origin = None
            self.since = None
            return False
        if self.origin is None:
            if len(self.samples) < 30:
                return False
            self.origin = np.median(self.samples, axis=0)
        x, y, depth = np.abs(eye - self.origin)
        if max(x, y) <= 3 and depth <= 0.15 * self.origin[2]:
            self.since = None
            return False
        if self.since is None:
            self.since = stamp
        return stamp - self.since >= 500


class Tracker:
    """Maintain a five-sample trailing median and fit only completed calibration windows."""

    def __init__(self, events):
        """Keep calibration times and labels. Evaluation labels never enter the tracker."""
        self.windows = deque(
            event for event in events if event["set"] == "anchor" or (event["set"] == "calib" and event["round"] == 1)
        )
        self.samples = []
        self.labels = []
        self.centres = []
        self.mapping = None
        self.history = deque(maxlen=5)
        self.last = None

    def close_window(self):
        """Fit after the last known target for this pose. Fail closed if data are insufficient."""
        event = self.windows.popleft()
        if len(self.samples) >= 3:
            self.centres.append(np.median(self.samples, axis=0))
            self.labels.append([100 * event["fx"], 100 * event["fy"]])
        self.samples.clear()
        if self.windows and self.windows[0]["round"] == event["round"]:
            return
        minimum = 4 if event["set"] == "anchor" else 6
        self.mapping = None
        if len(self.labels) >= minimum:
            self.mapping = anchors.affine(np.array(self.centres), np.array(self.labels))
        self.centres.clear()
        self.labels.clear()
        self.history.clear()

    def update(self, stamp, yaw, pitch):
        """Return current (x%, y%, cell) or None during calibration or tracking loss."""
        while self.windows and stamp >= self.windows[0]["offset_ms"]:
            self.close_window()
        if self.last is not None and stamp - self.last > 80:
            self.history.clear()
        self.last = stamp
        if yaw == "" or not np.isfinite([yaw, pitch]).all():
            self.history.clear()
            return None
        if self.windows and stamp >= self.windows[0]["use_from_ms"]:
            self.samples.append([yaw, pitch])
            self.mapping = None
            return None
        if self.mapping is None:
            return None
        self.history.append([yaw, pitch])
        angles = np.median(self.history, axis=0, keepdims=True)
        x, y = self.mapping(angles, None)[0]
        return x, y, anchors.strict_cell(x, y)


class Adaptive:
    """Use calibrated rays after displacement, or local anchors when available."""

    def __init__(self, events):
        """Set up two causal maps with identical initial labels."""
        self.monitor = PoseMonitor()
        self.direct = Tracker(events)
        self.initial = [event for event in events if event["set"] == "calib" and event["round"] == 1]
        self.ray = Tracker(self.initial)
        self.local_start = min((event["use_from_ms"] for event in events if event["set"] == "anchor"), default=np.inf)

    def update(self, stamp, yaw, pitch, eye):
        """Return the chosen screen position and displacement from the first pose."""
        calibrating = compare.dec39.point_at(self.initial, stamp) is not None
        changed = self.monitor.update(stamp, eye, calibrating)
        direct = self.direct.update(stamp, yaw, pitch)
        if eye is None or yaw == "":
            self.ray.update(stamp, "", "")
            return direct, changed
        # The installed Pipeline assigns the model's yaw output to pitch and vice versa.
        direction = compare.gaze_direction(np.array([pitch]), np.array([yaw]))
        x, y = compare.ray_plane_points(np.asarray(eye)[None], direction)[0]
        projected = self.ray.update(stamp, x, y)
        if changed and stamp < self.local_start and projected is not None:
            return projected, changed
        return direct, changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        self_test()
    else:
        parser.print_help()
