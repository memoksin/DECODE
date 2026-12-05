"""DEC-84: how well do fixations land on known screen points? Uses a pilot.html recording (DEC-39).

  fixations.py rec/pilot-X.webm    first: writes rec/pilot-X-gaze.csv (L2CS, slow)
  accuracy.py rec/pilot-X.webm --diag-in 16.2
  accuracy.py --test               self-check (numpy only)

Calibration is fitted on the 9 'calib' points straight to screen fractions (0-1), so the output does
not depend on the screen's resolution. Fixations are scored on the 8 held-out 'eval' points:
error in % of screen width/height, in degrees, and whether the fixation lands in the right 3x3 cell.
"""

import argparse
import csv
import io
import sys
from pathlib import Path

import fixations as fx_mod
import numpy as np

dec39 = fx_mod.dec39


def fit_calibration(rows, events):
    """Gaze (yaw, pitch) -> screen fraction (fx, fy), from frames inside the calib windows."""
    F, XY = [], []
    for r in rows:
        if r["yaw"] in ("", None):
            continue
        e = dec39.point_at(events, float(r["t_ms"]))
        if e is not None and e["set"] == "calib":
            F.append([float(r["yaw"]), float(r["pitch"])])
            XY.append([100 * e["fx"], 100 * e["fy"]])  # percent: fixations() rounds to 0.1
    if len(F) < 60:
        sys.exit(f"calibration: only {len(F)} calib frames with a face")
    return dec39.fit(np.array(F), np.array(XY)), len(F)


def cell(x, y):
    return int(np.clip(y * 3, 0, 2.999)) * 3 + int(np.clip(x * 3, 0, 2.999))


def score(fixes, events, sets=("eval",)):
    """One row per shown point: fixations whose middle falls in its window, duration-weighted."""
    out = []
    for e in events:
        if e["set"] not in sets:
            continue
        inside = [f for f in fixes if e["use_from_ms"] <= f["start_ms"] + f["dur_ms"] / 2 < e["offset_ms"]]
        row = {"set": e["set"], "round": e["round"], "idx": e["idx"], "fx": e["fx"], "fy": e["fy"]}
        if inside:
            w = np.array([f["dur_ms"] for f in inside])
            xy = np.array([[f["x_px"], f["y_px"]] for f in inside]) / 100  # percent of screen, see main()
            mx, my = (w[:, None] * xy).sum(0) / w.sum()
            hit_ms = sum(
                f["dur_ms"] for f in inside if cell(f["x_px"] / 100, f["y_px"] / 100) == cell(e["fx"], e["fy"])
            )
            row.update(
                n_fix=len(inside),
                fix_ms=round(float(w.sum())),
                x=round(float(mx), 3),
                y=round(float(my), 3),
                err_x_pct=round(100 * abs(mx - e["fx"]), 1),
                err_y_pct=round(100 * abs(my - e["fy"]), 1),
                cell_ok=cell(mx, my) == cell(e["fx"], e["fy"]),
                time_in_cell_pct=round(100 * hit_ms / w.sum()),
            )
        else:
            row.update(n_fix=0)
        out.append(row)
    return out


def add_degrees(rows, view, diag_in, dist_cm):
    w, h = view
    px_per_cm = np.hypot(w, h) / (diag_in * 2.54)
    for r in rows:
        if r["n_fix"]:
            p, t = np.array([[r["x"] * w, r["y"] * h]]), np.array([[r["fx"] * w, r["fy"] * h]])
            r["err_deg"] = round(float(dec39.px_to_deg(p, t, px_per_cm, dist_cm, np.array([w / 2, h / 2]))[0]), 1)


def summary(rows, label):
    ok = [r for r in rows if r["n_fix"]]
    if not ok:
        return f"| {label} | {len(rows)} | 0 | - | - | - | - | - |"
    m = lambda k: np.median([r[k] for r in ok])
    deg = f"{m('err_deg'):.1f}" if "err_deg" in ok[0] else "-"
    return (
        f"| {label} | {len(rows)} | {len(ok)} | {m('err_x_pct'):.1f} | {m('err_y_pct'):.1f} | {deg} | "
        f"{sum(r['cell_ok'] for r in ok)}/{len(ok)} | {m('time_in_cell_pct'):.0f} |"
    )


def selftest():
    events, rows, t = [], [], 0.0
    pts = [(fx, fy, "calib") for fy in (0.1, 0.5, 0.9) for fx in (0.1, 0.5, 0.9)] + [
        (0.43, 0.57, "eval"),
        (0.83, 0.17, "eval"),
    ]
    rng = np.random.default_rng(84)
    for i, (fx, fy, s) in enumerate(pts):
        events.append(
            {"round": 1, "set": s, "idx": i, "fx": fx, "fy": fy, "use_from_ms": t + 500, "offset_ms": t + 2000}
        )
        for k in range(60):  # gaze angle linear in screen position + noise
            yaw, pitch = 40 * fx - 20 + rng.normal(0, 0.3), 12 - 25 * fy + rng.normal(0, 0.3)
            rows.append({"t_ms": t + k * 33.3, "yaw": yaw, "pitch": pitch})
        t += 2000
    f, _ = fit_calibration(rows, events)
    fixes = fx_mod.fixations(rows, f)
    res = score(fixes, events)
    assert len(res) == 2 and all(r["n_fix"] and r["cell_ok"] for r in res), res
    assert all(r["err_x_pct"] < 2 and r["err_y_pct"] < 2 for r in res), res
    print("ok: eval fixations land on the held-out points and in the right cell")
    assert cell(0, 0) == 0 and cell(0.99, 0.99) == 8 and cell(1.0, 0.5) == 5
    print("ok: 3x3 cells\nall self-checks passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?", type=Path, help="pilot.html recording; its -gaze.csv and .json next to it")
    ap.add_argument("--diag-in", type=float, help="screen diagonal in inches, for errors in degrees")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.test:
        return selftest()
    if not a.video:
        ap.error("video path required")
    video = a.video.resolve()
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if not gaze_csv.exists():
        sys.exit(f"missing {gaze_csv.name}: run fixations.py on the video first")
    with open(gaze_csv, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    meta = dec39.load_meta(video)
    events = meta["events"]
    to_frac, n_cal = fit_calibration(rows, events)
    fixes = fx_mod.fixations(rows, to_frac)  # x_px/y_px hold percent of screen here
    res = {s: score(fixes, events, (s,)) for s in ("calib", "eval")}
    if a.diag_in and meta.get("distance_cm"):
        for r in res.values():
            add_degrees(r, dec39.viewport(meta), a.diag_in, meta["distance_cm"])
    out = video.with_name(video.stem + "-accuracy.csv")
    keys = ["set", "round", "idx", "fx", "fy", "n_fix", "fix_ms", "x", "y", "err_x_pct", "err_y_pct"]
    keys += ["err_deg", "cell_ok", "time_in_cell_pct"]
    fx_mod.write_csv(out, res["calib"] + res["eval"], keys)
    print(f"{video.name}: {len(fixes)} fixations, calibration on {n_cal} frames")
    print(
        "| points | shown | with fixation | median err x (% width) | median err y (% height) | median err (deg) "
        "| right 3x3 cell | median time in right cell (%) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    print(summary(res["eval"], "eval (held out)"))
    print(summary(res["calib"], "calib (fit on these)"))
    print(f"written {out.name}")


if __name__ == "__main__":
    main()
