"""DEC-84: how well do fixations land on known screen points? Uses a pilot.html recording (DEC-39).

  fixations.py rec/pilot-X.webm    first: writes rec/pilot-X-gaze.csv (L2CS, slow)
  accuracy.py rec/pilot-X.webm --diag-in 16.2
  accuracy.py --test               self-check (numpy only)

Calibration is fitted on the 9 'calib' points straight to percent of screen, so the output does
not depend on the screen's resolution. Fixations are scored on the 8 held-out 'eval' points:
error in % of screen width/height, in degrees, and whether the fixation lands in the right 3x3 cell.
"""

import argparse
import io
import sys
from pathlib import Path

import fixations as fx_mod
import numpy as np
from fixations import MIN_CALIB_FRAMES

dec39 = fx_mod.dec39


def fit_calibration(rows, events):
    """Gaze (yaw, pitch) -> screen percent (x_pct, y_pct), from frames inside the calib windows."""
    gaze_angles, screen_percent = [], []
    for row in rows:
        if row["yaw"] in ("", None):
            continue
        event = dec39.point_at(events, float(row["t_ms"]))
        if event is not None and event["set"] == "calib":
            gaze_angles.append([float(row["yaw"]), float(row["pitch"])])
            screen_percent.append([100 * event["fx"], 100 * event["fy"]])  # percent: fixations() rounds to 0.1
    if len(gaze_angles) < MIN_CALIB_FRAMES:
        sys.exit(f"calibration: only {len(gaze_angles)} calib frames with a face")
    return dec39.fit(np.array(gaze_angles), np.array(screen_percent)), len(gaze_angles)


def cell(x, y):
    """Index 0-8 of the 3x3 grid cell holding screen fractions (x, y), row by row."""
    return int(np.clip(y * 3, 0, 2.999)) * 3 + int(np.clip(x * 3, 0, 2.999))


def score_point(fixes, event):
    """Score one shown point: fixations whose middle falls in its window, duration-weighted."""
    inside = [
        fixation
        for fixation in fixes
        if event["use_from_ms"] <= fixation["start_ms"] + fixation["dur_ms"] / 2 < event["offset_ms"]
    ]
    row = {"set": event["set"], "round": event["round"], "idx": event["idx"], "fx": event["fx"], "fy": event["fy"]}
    if not inside:
        row.update(n_fix=0)
        return row
    weights = np.array([fixation["dur_ms"] for fixation in inside])
    fix_xy = np.array([[fixation["x_pct"], fixation["y_pct"]] for fixation in inside]) / 100
    mean_x, mean_y = (weights[:, None] * fix_xy).sum(0) / weights.sum()
    target_cell = cell(event["fx"], event["fy"])
    hit_ms = sum(
        fixation["dur_ms"]
        for fixation in inside
        if cell(fixation["x_pct"] / 100, fixation["y_pct"] / 100) == target_cell
    )
    row.update(
        n_fix=len(inside),
        fix_ms=round(float(weights.sum())),
        x=round(float(mean_x), 3),
        y=round(float(mean_y), 3),
        err_x_pct=round(100 * abs(mean_x - event["fx"]), 1),
        err_y_pct=round(100 * abs(mean_y - event["fy"]), 1),
        cell_ok=cell(mean_x, mean_y) == target_cell,
        time_in_cell_pct=round(100 * hit_ms / weights.sum()),
    )
    return row


def score(fixes, events, sets=("eval",)):
    """One row per shown point of the given sets (see score_point)."""
    return [score_point(fixes, event) for event in events if event["set"] in sets]


def add_degrees(rows, view, diag_in, dist_cm):
    """Add err_deg to each row with fixations: error on screen in degrees of visual angle."""
    width, height = view
    px_per_cm = np.hypot(width, height) / (diag_in * 2.54)
    screen_centre = np.array([width / 2, height / 2])
    for row in rows:
        if row["n_fix"]:
            gaze_px = np.array([[row["x"] * width, row["y"] * height]])
            target_px = np.array([[row["fx"] * width, row["fy"] * height]])
            error = dec39.px_to_deg(gaze_px, target_px, px_per_cm, dist_cm, screen_centre)[0]
            row["err_deg"] = round(float(error), 1)


def summary(rows, label):
    """One markdown table row: medians over the points that have fixations."""
    with_fix = [row for row in rows if row["n_fix"]]
    if not with_fix:
        return f"| {label} | {len(rows)} | 0 | - | - | - | - | - |"

    def median_of(key):
        return np.median([row[key] for row in with_fix])

    deg = f"{median_of('err_deg'):.1f}" if "err_deg" in with_fix[0] else "-"
    cells_ok = sum(row["cell_ok"] for row in with_fix)
    return (
        f"| {label} | {len(rows)} | {len(with_fix)} | {median_of('err_x_pct'):.1f} | "
        f"{median_of('err_y_pct'):.1f} | {deg} | {cells_ok}/{len(with_fix)} | {median_of('time_in_cell_pct'):.0f} |"
    )


def grid_points(fractions):
    """Calibration points (fx, fy, "calib") on a grid of the given screen fractions, row by row."""
    points = []
    for fy in fractions:
        for fx in fractions:
            points.append((fx, fy, "calib"))
    return points


def selftest():
    """Check calibration + scoring on synthetic gaze that is linear in screen position."""
    events, rows, time_ms = [], [], 0.0
    shown = grid_points((0.1, 0.5, 0.9)) + [(0.43, 0.57, "eval"), (0.83, 0.17, "eval")]
    rng = np.random.default_rng(84)
    for idx, (fx, fy, point_set) in enumerate(shown):
        events.append(
            {
                "round": 1,
                "set": point_set,
                "idx": idx,
                "fx": fx,
                "fy": fy,
                "use_from_ms": time_ms + 500,
                "offset_ms": time_ms + 2000,
            }
        )
        for frame in range(60):  # gaze angle linear in screen position + noise
            yaw = 40 * fx - 20 + rng.normal(0, 0.3)
            pitch = 12 - 25 * fy + rng.normal(0, 0.3)
            rows.append({"t_ms": time_ms + frame * 33.3, "yaw": yaw, "pitch": pitch})
        time_ms += 2000
    to_percent, _ = fit_calibration(rows, events)
    fixes = fx_mod.fixations(rows, to_percent)
    results = score(fixes, events)
    assert len(results) == 2 and all(result["n_fix"] and result["cell_ok"] for result in results), results
    assert all(result["err_x_pct"] < 2 and result["err_y_pct"] < 2 for result in results), results
    print("ok: eval fixations land on the held-out points and in the right cell")
    assert cell(0, 0) == 0 and cell(0.99, 0.99) == 8 and cell(1.0, 0.5) == 5
    print("ok: 3x3 cells\nall self-checks passed")


def parse_args():
    """Command line arguments; see the module docstring for usage."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path, help="pilot.html recording; its -gaze.csv and .json next to it")
    parser.add_argument("--diag-in", type=float, help="screen diagonal in inches, for errors in degrees")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if not args.test and not args.video:
        parser.error("video path required")
    return args


def is_edge_point(row):
    """True for a point outside the calibration square (calibration points sit at 10% and 90%)."""
    return min(row["fx"], row["fy"]) < 0.1 or max(row["fx"], row["fy"]) > 0.9


def eval_breakdown(held_out):
    """Held-out rows split by place (inner / edge) and by round, to show edge error and drift over time."""
    rounds = sorted({row["round"] for row in held_out})
    groups = [
        ("eval inner", [row for row in held_out if not is_edge_point(row)]),
        ("eval edge + corner", [row for row in held_out if is_edge_point(row)]),
    ]
    groups += [(f"eval round {number}", [row for row in held_out if row["round"] == number]) for number in rounds]
    return groups


def print_table(results, out_name, video_name, fixation_count, calib_frames):
    """Print the run header and the markdown accuracy table."""
    print(f"{video_name}: {fixation_count} fixations, calibration on {calib_frames} frames")
    print(
        "| points | shown | with fixation | median err x (% width) | median err y (% height) | median err (deg) "
        "| right 3x3 cell | median time in right cell (%) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    held_out = results["eval"]
    print(summary(held_out, "eval (held out)"))
    for label, rows in eval_breakdown(held_out):
        if rows:
            print(summary(rows, label))
    print(summary(results["calib"], "calib (fit on these)"))
    print(f"written {out_name}")


def main():
    """Command line entry: gaze CSV + events -> accuracy CSV and a printed table."""
    args = parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        return selftest()
    video = args.video.resolve()
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if not gaze_csv.exists():
        sys.exit(f"missing {gaze_csv.name}: run fixations.py on the video first")
    rows = fx_mod.read_gaze_csv(gaze_csv)
    meta = dec39.load_meta(video)
    events = meta["events"]
    to_percent, calib_frames = fit_calibration(rows, events)
    fixes = fx_mod.fixations(rows, to_percent)
    results = {point_set: score(fixes, events, (point_set,)) for point_set in ("calib", "eval")}
    if args.diag_in and meta.get("distance_cm"):
        for point_rows in results.values():
            add_degrees(point_rows, dec39.viewport(meta), args.diag_in, meta["distance_cm"])
    out = video.with_name(video.stem + "-accuracy.csv")
    keys = ["set", "round", "idx", "fx", "fy", "n_fix", "fix_ms", "x", "y", "err_x_pct", "err_y_pct"]
    keys += ["err_deg", "cell_ok", "time_in_cell_pct"]
    fx_mod.write_csv(out, results["calib"] + results["eval"], keys)
    print_table(results, out.name, video.name, len(fixes), calib_frames)


if __name__ == "__main__":
    main()
