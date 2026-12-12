"""DEC-84: recording (WebM) -> gaze per frame (L2CS-Net) -> fixation list (I-DT).

  fixations.py rec/session.webm                          fixations in gaze angles (no screen px)
  fixations.py rec/session.webm --calib rec/pilot-X.webm also screen % (x_pct, y_pct), 9-point calibration
  fixations.py rec/session.webm --reuse                  re-run fixation detection on the cached gaze CSV
  fixations.py --test                                    self-check (numpy only, no models)

--calib takes a pilot.html recording (DEC-39) of the same person at the same screen; its JSON must
sit next to it. The mapping is the DEC-39 one: ridge quadratic fitted on the calibration points, straight to
percent of screen width/height (so it does not depend on the screen's resolution).
Run with the DEC-45 env (models + weights, see experiments/dec-45/README.md):
  uv run --project ../dec-45 --python 3.12 python fixations.py rec/session.webm
"""

import argparse
import csv
import io
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-39"))
import analyze as dec39

SMOOTH = 5  # median filter, frames
DISPERSION = 3.0  # deg, (max-min yaw) + (max-min pitch); L2CS frame noise is ~1.3 deg median (DEC-39)
MIN_DUR = 100  # ms
MIN_CALIB_FRAMES = 60  # fewer calibration frames with a face (about 10 per point x 6 points): no fit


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


def keep_all(_time_ms):
    """Default frame filter for gaze_of: keep every frame."""
    return True


def gaze_of(video, keep=keep_all, step=1):
    """L2CS pitch/yaw per frame, for frames where `keep(time_ms)` is true.

    Returns:
        rows with t_ms, yaw, pitch ('' when no face), and an info dict.
    """
    import cv2

    dec45 = dec39.load_dec45()
    pipe = dec45.load_l2cs()
    cap = cv2.VideoCapture(str(video))
    rows, frames_read, first_time_ms, frames_used, l2cs_seconds = [], 0, None, 0, 0.0
    while True:
        frame_ok, frame = cap.read()
        if not frame_ok:
            break
        frame_time_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
        if first_time_ms is None:
            first_time_ms = frame_time_ms
        time_ms = frame_time_ms - first_time_ms
        frames_read += 1
        if (frames_read - 1) % step or not keep(time_ms):
            continue
        started = time.perf_counter()
        try:
            pitch_yaw = dec45.l2cs_measure(pipe, frame)
        except ValueError:  # RetinaFace found no face (see dec-39/analyze.py)
            pitch_yaw = None
        l2cs_seconds += time.perf_counter() - started
        frames_used += 1
        rows.append(
            {
                "t_ms": round(time_ms, 1),
                "yaw": pitch_yaw[1] if pitch_yaw else "",
                "pitch": pitch_yaw[0] if pitch_yaw else "",
            }
        )
    cap.release()
    if frames_read == 0:
        sys.exit(f"could not read any frame from {video}")
    return rows, {
        "frames_in_file": frames_read,
        "frames_analysed": frames_used,
        "ms_per_frame_l2cs": round(1000 * l2cs_seconds / max(frames_used, 1), 1),
    }


def calibration(video):
    """Fit gaze -> screen percent (x_pct, y_pct) on the 'calib' points of a pilot.html recording."""
    meta = dec39.load_meta(video)
    events = meta["events"]

    def in_calib_window(time_ms):
        event = dec39.point_at(events, time_ms)
        return event is not None and event["set"] == "calib"

    rows, _ = gaze_of(video, keep=in_calib_window)
    gaze_angles, screen_percent = [], []
    for row in rows:
        event = dec39.point_at(events, row["t_ms"])
        if event is not None and row["yaw"] != "":  # rounded t_ms can fall just past a window edge
            gaze_angles.append([row["yaw"], row["pitch"]])
            screen_percent.append([100 * event["fx"], 100 * event["fy"]])
    shown_points = {(event["round"], event["idx"]) for event in events if event["set"] == "calib"}
    if len(gaze_angles) < MIN_CALIB_FRAMES:
        sys.exit(f"calibration: only {len(gaze_angles)} frames with a face in {video.name}")
    return dec39.fit(np.array(gaze_angles), np.array(screen_percent)), len(shown_points)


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


def parse_args():
    """Command line arguments; see the module docstring for usage."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument(
        "--calib",
        type=Path,
        help="pilot.html recording (+ JSON) of the same person and screen",
    )
    parser.add_argument("--step", type=int, default=1, help="use every Nth frame (L2CS is slow on CPU)")
    parser.add_argument("--dispersion", type=float, default=DISPERSION, help="I-DT threshold, deg")
    parser.add_argument("--min-dur", type=float, default=MIN_DUR, help="minimum fixation, ms")
    parser.add_argument("--reuse", action="store_true", help="use the cached gaze CSV")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if not args.test:
        if not args.video:
            parser.error("video path required")
        if args.step < 1:
            parser.error("--step must be >= 1")
    return args


def main():
    """Command line entry: video -> gaze CSV -> fixations CSV, plus a JSON summary."""
    args = parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows console: °
        sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        return selftest()
    video = args.video.resolve()
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if args.reuse:
        rows = read_gaze_csv(gaze_csv)
        info = {}
    else:
        rows, info = gaze_of(video, step=args.step)
        write_csv(gaze_csv, rows, ["t_ms", "yaw", "pitch"])
    to_screen, calib_points = calibration(args.calib.resolve()) if args.calib else (None, 0)
    found = fixations(rows, to_screen, args.dispersion, args.min_dur)
    keys = ["start_ms", "dur_ms", "yaw", "pitch", "n"] + (["x_pct", "y_pct"] if to_screen else [])
    out = video.with_name(video.stem + "-fixations.csv")
    write_csv(out, found, keys)
    frames_with_face = sum(row["yaw"] not in ("", None) for row in rows)
    calibration_text = f"{args.calib.name} ({calib_points} points)" if args.calib else "none: angles only"
    summary = dict(
        info,
        frames_with_face=frames_with_face,
        fixations=len(found),
        time_in_fixations_ms=round(sum(fixation["dur_ms"] for fixation in found)),
        calibration=calibration_text,
    )
    print(json.dumps(summary, indent=2))
    print(f"written {gaze_csv.name}, {out.name}")


if __name__ == "__main__":
    main()
