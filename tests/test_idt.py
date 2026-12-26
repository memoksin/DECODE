"""Self-checks for idt."""

import numpy as np
from idt import fixations, idt


def selftest():
    """Check I-DT on synthetic gaze: three fixations, a drift, empty input, screen mapping."""
    # The same four samples must pass at any offset on the 30 Hz clock.
    angles = np.zeros((4, 2))
    for offset in (0, 15, 15000):
        stamps = np.arange(offset, offset + 4) * (1000 / 30)
        assert idt(stamps, angles) == [(0, 3)]
        stamps[-1] -= 0.001
        assert idt(stamps, angles) == []
    rng = np.random.default_rng(84)
    # 3 fixations of 400 ms at 30 fps, saccades of 2 frames between, L2CS-like noise 0.8 deg
    targets = [(-10, 5), (0, 0), (8, -6)]
    rows, time_ms = [], 0.0
    for k, (yaw, pitch) in enumerate(targets):
        for _ in range(12):
            rows.append({"t_ms": time_ms, "yaw": yaw + rng.normal(0, 0.8), "pitch": pitch + rng.normal(0, 0.8)})
            time_ms += 33.3
        if k < 2:
            next_yaw, next_pitch = targets[k + 1]
            for fraction in (0.33, 0.66):
                rows.append(
                    {
                        "t_ms": time_ms,
                        "yaw": yaw + fraction * (next_yaw - yaw),
                        "pitch": pitch + fraction * (next_pitch - pitch),
                    }
                )
                time_ms += 33.3
    rows.insert(5, {"t_ms": rows[4]["t_ms"] + 1, "yaw": "", "pitch": ""})  # a no-face frame is skipped
    found = fixations(rows)
    assert len(found) == 3, found
    for fixation, (yaw, pitch) in zip(found, targets, strict=False):
        assert abs(fixation["yaw"] - yaw) < 1 and abs(fixation["pitch"] - pitch) < 1, fixation
        assert fixation["dur_ms"] >= 250, fixation
    print("ok: 3 fixations found at the right gaze angles")
    # steady movement with no stop must give no fixation
    drift = [{"t_ms": i * 33.3, "yaw": i * 1.5, "pitch": 0.0} for i in range(60)]  # 45 deg/s
    assert fixations(drift) == [], fixations(drift)
    print("ok: smooth pursuit / drift is not a fixation")
    assert fixations([]) == [] and fixations([{"t_ms": 0, "yaw": "", "pitch": ""}]) == []

    def angles_to_percent(gaze_angles):
        return np.column_stack([50 + 2 * gaze_angles[:, 0], 50 - 2 * gaze_angles[:, 1]])

    # the screen mapping is applied to the fixation centre
    found = fixations(rows, to_screen=angles_to_percent)
    assert abs(found[1]["x_pct"] - 50) < 3 and abs(found[1]["y_pct"] - 50) < 3, found[1]
    print("ok: screen % mapping\nall self-checks passed")
