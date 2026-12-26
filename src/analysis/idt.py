"""Fixation extraction (I-DT) from per-frame gaze angles, and the gaze/fixation CSV files.

idt.py --test   self-check (numpy only, no models)
"""

import argparse
import csv

import numpy as np
from gaze import gaze_of, keep_all

__all__ = [
    "DISPERSION",
    "MIN_DUR",
    "SMOOTH",
    "dispersion",
    "fixations",
    "gaze_of",
    "idt",
    "keep_all",
    "read_gaze_csv",
    "selftest",
    "smooth",
    "write_csv",
]

SMOOTH = 5  # median filter, frames
DISPERSION = 3.0  # deg, (max-min yaw) + (max-min pitch); L2CS frame noise is ~1.3 deg median (DEC-39)
MIN_DUR = 100  # ms


def smooth(values, window=SMOOTH):
    """Running median over `window` samples (edges use what is there)."""
    half = window // 2
    return np.array([np.median(values[max(0, i - half) : i + half + 1], 0) for i in range(len(values))])


def dispersion(gaze_angles):
    """I-DT dispersion: (max-min yaw) + (max-min pitch), in degrees."""
    return np.ptp(gaze_angles[:, 0]) + np.ptp(gaze_angles[:, 1])


def idt(times_ms, gaze_angles, max_dispersion=DISPERSION, min_dur=MIN_DUR):
    """I-DT (Salvucci & Goldberg 2000).

    Args:
        times_ms: (n,) frame times in ms.
        gaze_angles: (n, 2) yaw/pitch in deg.
        max_dispersion: largest allowed dispersion, deg.
        min_dur: shortest fixation, ms.

    Returns:
        [(first, last)] sample indices of each fixation, both inclusive.
    """
    found = []
    # Allow sub-nanosecond cancellation when subtracting two floating-point timestamps.
    minimum_ms = min_dur - 1e-7
    first, count = 0, len(times_ms)
    while first < count:
        last = first
        while last + 1 < count and times_ms[last] - times_ms[first] < minimum_ms:
            last += 1
        too_short = times_ms[last] - times_ms[first] < minimum_ms
        if too_short or dispersion(gaze_angles[first : last + 1]) > max_dispersion:
            first += 1
            continue
        while last + 1 < count and dispersion(gaze_angles[first : last + 2]) <= max_dispersion:
            last += 1
        found.append((first, last))
        first = last + 1
    return found


def fixations(rows, to_screen=None, max_dispersion=DISPERSION, min_dur=MIN_DUR):
    """Fixation list from gaze rows (t_ms, yaw, pitch); rows without a face are skipped.

    `to_screen` maps (n, 2) gaze angles to (n, 2) screen percent; if given, x_pct/y_pct are added.
    """
    with_face = [row for row in rows if row["yaw"] not in ("", None)]
    if len(with_face) < 2:
        return []
    times_ms = np.array([float(row["t_ms"]) for row in with_face])
    gaze_angles = smooth(np.array([[float(row["yaw"]), float(row["pitch"])] for row in with_face]))
    frame_ms = float(np.median(np.diff(times_ms)))  # the last sample lasts one frame
    found = []
    for first, last in idt(times_ms, gaze_angles, max_dispersion, min_dur):
        centre = gaze_angles[first : last + 1].mean(0)
        fixation = {
            "start_ms": times_ms[first],
            "dur_ms": round(float(times_ms[last] - times_ms[first]) + frame_ms, 1),
            "yaw": round(centre[0], 2),
            "pitch": round(centre[1], 2),
            "n": last - first + 1,
        }
        if to_screen:
            x_pct, y_pct = to_screen(centre[None])[0]
            fixation.update(x_pct=round(x_pct, 1), y_pct=round(y_pct, 1))
        found.append(fixation)
    return found


def write_csv(path, rows, keys):
    """Write dict `rows` to a CSV with columns `keys` (other dict keys are ignored)."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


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


def read_gaze_csv(path):
    """Read a cached gaze CSV back into row dicts."""
    with open(path, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    """Command line entry: only the self-check."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        selftest()


if __name__ == "__main__":
    main()
