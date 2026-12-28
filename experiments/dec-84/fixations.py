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
import io
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-39"))
import analyze as dec39

sys.path.append(str(HERE.parents[1] / "src/analysis"))
sys.path.append(str(HERE.parent / "dec-45"))
import idt as analysis
from gaze import gaze_of

SMOOTH = analysis.SMOOTH
DISPERSION = analysis.DISPERSION
MIN_DUR = analysis.MIN_DUR
smooth = analysis.smooth
dispersion = analysis.dispersion
idt = analysis.idt
fixations = analysis.fixations
write_csv = analysis.write_csv
read_gaze_csv = analysis.read_gaze_csv
selftest = analysis.selftest

MIN_CALIB_FRAMES = 60  # fewer calibration frames with a face (about 10 per point x 6 points): no fit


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
