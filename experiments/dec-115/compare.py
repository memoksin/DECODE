"""DEC-115: does the eye position from head.py make the gaze -> screen mapping more accurate?

  compare.py ../dec-39/rec/pilot-X.webm   needs pilot-X-gaze.csv (dec-84/fixations.py), pilot-X-head.csv (head.py)
  compare.py --test                       self-check (numpy only)

Fixations are found once, on the L2CS angles (same as DEC-84), so every method scores the same fixations.
Each method maps a fixation (its frames averaged) to screen percent, fitted on the calib points only:
  A   ridge quadratic on (yaw, pitch): the current DEC-84 mapping
  B   ridge quadratic on (yaw, pitch, eye x, y, z)
  C0  geometric, eye fixed at its median calib position: gaze ray -> camera plane z = 0 (cm),
      then the same ridge quadratic as A, from plane cm to screen %
  C   geometric with the eye position of each fixation (the head-movement correction)
C minus C0 is the effect of following the eye; C0 vs A shows what the geometric form costs or gains alone.
The screen is taken as the camera plane (z = 0); the ridge fit absorbs its offset, size and small tilt.
An affine fit was tried first and lost 1-3 cells to A with the head still (7 Dec 2026), so C uses the ridge.
Run with the DEC-45 env: uv run --project ../../src/analysis --python 3.12 python compare.py ../dec-39/rec/pilot-X.webm
"""

import argparse
import csv
import io
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-84"))
import accuracy
import fixations as fx_mod

dec39 = accuracy.dec39
METHODS = ("A", "B", "C0", "C")
TIME_MATCH_MS = 1.0  # gaze and head CSVs come from the same frames; their times must agree


def gaze_direction(yaw_deg, pitch_deg):
    """Unit gaze vectors (n, 3) from L2CS yaw/pitch, same formula as dec-45 run.py gaze_vector()."""
    yaw, pitch = np.radians(yaw_deg), np.radians(pitch_deg)
    return np.column_stack([-np.cos(pitch) * np.sin(yaw), -np.sin(pitch), -np.cos(pitch) * np.cos(yaw)])


def ray_plane_points(eyes_cm, directions):
    """Where each gaze ray from the eye meets the camera plane z = 0, as (n, 2) x/y in cm."""
    steps = -eyes_cm[:, 2] / directions[:, 2]
    return eyes_cm[:, :2] + steps[:, None] * directions[:, :2]


def read_frames(video):
    """Per-frame arrays from the gaze and head CSVs: t_ms, yaw, pitch, eye (mean of both eyes, cm), ok mask."""
    stem = video.with_suffix("")
    with open(f"{stem}-gaze.csv", newline="", encoding="utf-8") as file:
        gaze_rows = list(csv.DictReader(file))
    with open(f"{stem}-head.csv", newline="", encoding="utf-8") as file:
        head_rows = list(csv.DictReader(file))
    if len(gaze_rows) != len(head_rows):
        sys.exit(f"gaze has {len(gaze_rows)} frames, head has {len(head_rows)}: rerun one of them")
    times = np.array([float(row["t_ms"]) for row in gaze_rows])
    head_times = np.array([float(row["t_ms"]) for row in head_rows])
    if np.abs(times - head_times).max() > TIME_MATCH_MS:
        sys.exit("gaze and head frame times differ: not the same video run")
    ok = np.array([row["yaw"] != "" and head["face"] == "1" for row, head in zip(gaze_rows, head_rows, strict=True)])
    angles = np.array([[float(row["yaw"] or "nan"), float(row["pitch"] or "nan")] for row in gaze_rows])
    eye_columns = ["left_eye_x", "left_eye_y", "left_eye_z", "right_eye_x", "right_eye_y", "right_eye_z"]
    eyes = np.array([[float(head[name] or "nan") for name in eye_columns] for head in head_rows])
    eye_mid = (eyes[:, :3] + eyes[:, 3:]) / 2
    return {"t_ms": times, "angles": angles, "eye": eye_mid, "ok": ok}


def calib_frames(frames, events):
    """Indices of usable frames inside calib windows, and their target screen percent."""
    indices, targets = [], []
    for index, time_ms in enumerate(frames["t_ms"]):
        event = dec39.point_at(events, time_ms)
        if frames["ok"][index] and event is not None and event["set"] == "calib":
            indices.append(index)
            targets.append([100 * event["fx"], 100 * event["fy"]])
    return np.array(indices), np.array(targets)


def fit_methods(frames, events):
    """Fit every method on the calib frames; returns {method: function (angles, eyes) -> screen %}."""
    indices, targets = calib_frames(frames, events)
    angles, eyes = frames["angles"][indices], frames["eye"][indices]
    fixed_eye = np.median(eyes, axis=0)
    ridge_a = dec39.fit(angles, targets)
    ridge_b = dec39.fit(np.column_stack([angles, eyes]), targets)
    ridge_c0 = dec39.fit(ray_plane_points(np.tile(fixed_eye, (len(angles), 1)), gaze_direction(*angles.T)), targets)
    ridge_c = dec39.fit(ray_plane_points(eyes, gaze_direction(*angles.T)), targets)

    def method_a(new_angles, new_eyes):
        """Current mapping: angles only."""
        return ridge_a(new_angles)

    def method_b(new_angles, new_eyes):
        """Ridge with the eye position as extra features."""
        return ridge_b(np.column_stack([new_angles, new_eyes]))

    def method_c0(new_angles, new_eyes):
        """Geometric, eye held at its calibration position."""
        fixed = np.tile(fixed_eye, (len(new_angles), 1))
        return ridge_c0(ray_plane_points(fixed, gaze_direction(*new_angles.T)))

    def method_c(new_angles, new_eyes):
        """Geometric, eye followed frame by frame."""
        return ridge_c(ray_plane_points(new_eyes, gaze_direction(*new_angles.T)))

    return {"A": method_a, "B": method_b, "C0": method_c0, "C": method_c}, len(indices)


def fixation_means(frames, found):
    """Mean angles and eye position over the usable frames of each fixation."""
    angle_means, eye_means = [], []
    for fixation in found:
        inside = (frames["t_ms"] >= fixation["start_ms"]) & (frames["t_ms"] < fixation["start_ms"] + fixation["dur_ms"])
        usable = inside & frames["ok"]
        angle_means.append(frames["angles"][usable].mean(0))
        eye_means.append(frames["eye"][usable].mean(0))
    return np.array(angle_means), np.array(eye_means)


def score_method(mapping, frames, found, events):
    """accuracy.py rows for the eval points, with fixations placed by one mapping."""
    angle_means, eye_means = fixation_means(frames, found)
    screen = mapping(angle_means, eye_means)
    placed = [
        dict(fixation, x_pct=float(x_pct), y_pct=float(y_pct))
        for fixation, (x_pct, y_pct) in zip(found, screen, strict=True)
    ]
    return accuracy.score(placed, events, ("eval",))


def has_usable_frame(frames, fixation):
    """True when at least one frame of the fixation has both a gaze and a head estimate."""
    inside = (frames["t_ms"] >= fixation["start_ms"]) & (frames["t_ms"] < fixation["start_ms"] + fixation["dur_ms"])
    return bool((inside & frames["ok"]).any())


def selftest():
    """Synthetic: the gaze ray from a moved eye still hits its target; holding the eye fixed (C0) misses."""
    eyes = np.array([[0.0, 0.0, 60.0], [5.0, 0.0, 60.0]])
    straight = gaze_direction(np.array([0.0, 0.0]), np.array([0.0, 0.0]))
    plane = ray_plane_points(eyes, straight)
    assert np.allclose(plane, [[0, 0], [5, 0]]), plane

    # targets on a 10 cm grid at z = 0; the eye looks at each from two head positions
    targets_cm = np.array([[x, y] for y in (-5.0, 0.0, 5.0) for x in (-5.0, 0.0, 5.0)])
    rows = []
    for eye in ([0.0, 0.0, 60.0], [4.0, 1.0, 55.0]):
        for target in targets_cm:
            direction = np.array([target[0] - eye[0], target[1] - eye[1], -eye[2]])
            direction /= np.linalg.norm(direction)
            pitch = np.degrees(-np.arcsin(direction[1]))
            yaw = np.degrees(np.arctan2(-direction[0], -direction[2]))
            rows.append((eye, yaw, pitch, target))
    eyes = np.array([row[0] for row in rows])
    angles = np.array([[row[1], row[2]] for row in rows])
    assert np.allclose(gaze_direction(*angles.T)[:, 2] < 0, True)
    recovered = ray_plane_points(eyes, gaze_direction(*angles.T))
    assert np.allclose(recovered, [row[3] for row in rows], atol=1e-6), recovered

    fixed = np.tile(eyes[0], (9, 1))  # ignore the head move, as C0 does
    wrong = ray_plane_points(fixed, gaze_direction(*angles[9:].T))
    assert np.abs(wrong - targets_cm).max() > 3  # off by more than 3 cm on the screen plane
    print("compare.py self-check passed")


def print_tables(name, results, calib_count, dropped):
    """Markdown table: one row per eval group, one column block per method."""
    print(f"{name}: {calib_count} calib frames, {dropped} fixations without head/gaze dropped")
    print("| points | " + " | ".join(f"{method} err x/y (%) | {method} cell" for method in METHODS) + " |")
    print("|---|" + "---|---|" * len(METHODS))
    groups = [("eval (all)", None)] + [(label, None) for label, _ in accuracy.eval_breakdown(results["A"])]
    for label, _ in groups:
        cells = []
        for method in METHODS:
            rows = results[method] if label == "eval (all)" else dict(accuracy.eval_breakdown(results[method]))[label]
            with_fix = [row for row in rows if row["n_fix"]]
            if not with_fix:
                cells.append("- | -")
                continue
            err_x = np.median([row["err_x_pct"] for row in with_fix])
            err_y = np.median([row["err_y_pct"] for row in with_fix])
            hits = sum(row["cell_ok"] for row in with_fix)
            cells.append(f"{err_x:.1f} / {err_y:.1f} | {hits}/{len(with_fix)}")
        print(f"| {label} | " + " | ".join(cells) + " |")


def main():
    """Command line entry: one pilot recording -> printed comparison table."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--diag-in", type=float, help="Also print the DEC-84 angular error for a fixed distance")
    args = parser.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        return selftest()
    if not args.video:
        parser.error("video path required")
    video = args.video.resolve()
    meta = dec39.load_meta(video)
    events = meta["events"]
    frames = read_frames(video)
    gaze_rows = fx_mod.read_gaze_csv(video.with_name(video.stem + "-gaze.csv"))
    found = fx_mod.fixations(gaze_rows)
    kept = [fixation for fixation in found if has_usable_frame(frames, fixation)]
    mappings, calib_count = fit_methods(frames, events)
    results = {method: score_method(mappings[method], frames, kept, events) for method in METHODS}
    print_tables(video.name, results, calib_count, len(found) - len(kept))
    if args.diag_in is not None:
        distance = meta.get("distance_cm")
        if not distance or distance <= 0 or not np.isfinite(args.diag_in) or args.diag_in <= 0:
            parser.error("Expected positive distance_cm and screen diagonal")
        print("Fixed-distance estimate using DEC-84 geometry")
        print("| method | shown | with fixation | err x % | err y % | deg | right cell | time in right cell % |")
        print("|---|---|---|---|---|---|---|---|")
        # DEC-84 maps a smoothed fixation center; A maps the raw mean within those bounds.
        original, _ = accuracy.fit_calibration(gaze_rows, events)
        baseline = accuracy.score(fx_mod.fixations(gaze_rows, original), events)
        for method, rows in {"DEC-84": baseline, **results}.items():
            accuracy.add_degrees(rows, dec39.viewport(meta), args.diag_in, distance)
            print(accuracy.summary(rows, method))


if __name__ == "__main__":
    main()
