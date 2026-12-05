"""DEC-84: recording (WebM) -> gaze per frame (L2CS-Net) -> fixation list (I-DT).

  fixations.py rec/session.webm                          fixations in gaze angles (no screen px)
  fixations.py rec/session.webm --calib rec/pilot-X.webm also screen px, mapped with a 9-point calibration
  fixations.py rec/session.webm --reuse                  re-run fixation detection on the cached gaze CSV
  fixations.py --test                                    self-check (numpy only, no models)

--calib takes a pilot.html recording (DEC-39) of the same person at the same screen; its JSON must
sit next to it. The mapping is the DEC-39 one: ridge quadratic fitted on the calibration points.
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


def smooth(a, k=SMOOTH):
    """Running median over k samples (edges use what is there)."""
    h = k // 2
    return np.array([np.median(a[max(0, i - h) : i + h + 1], 0) for i in range(len(a))])


def idt(t, g, disp=DISPERSION, min_dur=MIN_DUR):
    """I-DT (Salvucci & Goldberg 2000). t: (n,) ms, g: (n, 2) yaw/pitch deg. Returns [(i0, i1)] inclusive."""
    D = lambda s: np.ptp(s[:, 0]) + np.ptp(s[:, 1])
    out, i, n = [], 0, len(t)
    while i < n:
        j = i
        while j + 1 < n and t[j] - t[i] < min_dur:
            j += 1
        if t[j] - t[i] < min_dur or D(g[i : j + 1]) > disp:
            i += 1
            continue
        while j + 1 < n and D(g[i : j + 2]) <= disp:
            j += 1
        out.append((i, j))
        i = j + 1
    return out


def gaze_of(video, keep=lambda t: True, step=1):
    """L2CS pitch/yaw per frame. Rows: t_ms, yaw, pitch ('' when no face). Returns rows, info."""
    import cv2

    sys.path.insert(0, str(dec39.DEC45))
    import run as dec45

    pipe = dec45.load_l2cs()
    cap = cv2.VideoCapture(str(video))
    rows, n, t0, used, sec = [], 0, None, 0, 0.0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = cap.get(cv2.CAP_PROP_POS_MSEC)
        t0 = t if t0 is None else t0
        n += 1
        if (n - 1) % step or not keep(t - t0):
            continue
        s = time.perf_counter()
        try:
            g = dec45.l2cs_measure(pipe, frame)
        except ValueError:  # RetinaFace found no face (see dec-39/analyze.py)
            g = None
        sec += time.perf_counter() - s
        used += 1
        rows.append({"t_ms": round(t - t0, 1), "yaw": g[1] if g else "", "pitch": g[0] if g else ""})
    cap.release()
    if n == 0:
        sys.exit(f"could not read any frame from {video}")
    return rows, {
        "frames_in_file": n,
        "frames_analysed": used,
        "ms_per_frame_l2cs": round(1000 * sec / max(used, 1), 1),
    }


def calibration(video):
    """Fit gaze -> screen px on the 'calib' points of a pilot.html recording."""
    meta = dec39.load_meta(video)
    dpr = meta["screen"]["device_pixel_ratio"]
    rows, _ = gaze_of(
        video,
        keep=lambda t: (e := dec39.point_at(meta["events"], t)) is not None and e["set"] == "calib",
    )
    F, XY = [], []
    for r in rows:
        e = dec39.point_at(meta["events"], r["t_ms"])
        if e is not None and r["yaw"] != "":  # rounded t_ms can fall just past a window edge
            F.append([r["yaw"], r["pitch"]])
            XY.append([e["x_css"] * dpr, e["y_css"] * dpr])
    pts = {(e["round"], e["idx"]) for e in meta["events"] if e["set"] == "calib"}
    if len(F) < 6 * 10:
        sys.exit(f"calibration: only {len(F)} frames with a face in {video.name}")
    return dec39.fit(np.array(F), np.array(XY)), len(pts)


def fixations(rows, to_px=None, disp=DISPERSION, min_dur=MIN_DUR):
    ok = [r for r in rows if r["yaw"] not in ("", None)]
    if len(ok) < 2:
        return []
    t = np.array([float(r["t_ms"]) for r in ok])
    g = smooth(np.array([[float(r["yaw"]), float(r["pitch"])] for r in ok]))
    dt = float(np.median(np.diff(t)))  # the last sample lasts one frame
    out = []
    for i0, i1 in idt(t, g, disp, min_dur):
        c = g[i0 : i1 + 1].mean(0)
        f = {
            "start_ms": t[i0],
            "dur_ms": round(float(t[i1] - t[i0]) + dt, 1),
            "yaw": round(c[0], 2),
            "pitch": round(c[1], 2),
            "n": i1 - i0 + 1,
        }
        if to_px:
            x, y = to_px(c[None])[0]
            f.update(x_px=round(x, 1), y_px=round(y, 1))
        out.append(f)
    return out


def write_csv(path, rows, keys):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def selftest():
    rng = np.random.default_rng(84)
    # 3 fixations of 400 ms at 30 fps, saccades of 2 frames between, L2CS-like noise 0.8 deg
    targets = [(-10, 5), (0, 0), (8, -6)]
    rows, t = [], 0.0
    for k, (y, p) in enumerate(targets):
        for _ in range(12):
            rows.append({"t_ms": t, "yaw": y + rng.normal(0, 0.8), "pitch": p + rng.normal(0, 0.8)})
            t += 33.3
        if k < 2:
            ny, np_ = targets[k + 1]
            for a in (0.33, 0.66):
                rows.append({"t_ms": t, "yaw": y + a * (ny - y), "pitch": p + a * (np_ - p)})
                t += 33.3
    rows.insert(5, {"t_ms": rows[4]["t_ms"] + 1, "yaw": "", "pitch": ""})  # a no-face frame is skipped
    fx = fixations(rows)
    assert len(fx) == 3, fx
    for f, (y, p) in zip(fx, targets, strict=False):
        assert abs(f["yaw"] - y) < 1 and abs(f["pitch"] - p) < 1 and f["dur_ms"] >= 250, f
    print("ok: 3 fixations found at the right gaze angles")
    # steady movement with no stop must give no fixation
    drift = [{"t_ms": i * 33.3, "yaw": i * 1.5, "pitch": 0.0} for i in range(60)]  # 45 deg/s
    assert fixations(drift) == [], fixations(drift)
    print("ok: smooth pursuit / drift is not a fixation")
    assert fixations([]) == [] and fixations([{"t_ms": 0, "yaw": "", "pitch": ""}]) == []
    # px mapping is applied to the fixation centre
    fx = fixations(rows, to_px=lambda G: np.column_stack([960 + 50 * G[:, 0], 540 - 50 * G[:, 1]]))
    assert abs(fx[1]["x_px"] - 960) < 50 and abs(fx[1]["y_px"] - 540) < 50, fx[1]
    print("ok: screen px mapping\nall self-checks passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?", type=Path)
    ap.add_argument(
        "--calib",
        type=Path,
        help="pilot.html recording (+ JSON) of the same person and screen",
    )
    ap.add_argument("--step", type=int, default=1, help="use every Nth frame (L2CS is slow on CPU)")
    ap.add_argument("--dispersion", type=float, default=DISPERSION, help="I-DT threshold, deg")
    ap.add_argument("--min-dur", type=float, default=MIN_DUR, help="minimum fixation, ms")
    ap.add_argument("--reuse", action="store_true", help="use the cached gaze CSV")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows console: °
        sys.stdout.reconfigure(encoding="utf-8")
    if a.test:
        return selftest()
    if not a.video:
        ap.error("video path required")
    if a.step < 1:
        ap.error("--step must be >= 1")
    video = a.video.resolve()
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if a.reuse:
        with open(gaze_csv, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        info = {}
    else:
        rows, info = gaze_of(video, step=a.step)
        write_csv(gaze_csv, rows, ["t_ms", "yaw", "pitch"])
    to_px, n_cal = calibration(a.calib.resolve()) if a.calib else (None, 0)
    fx = fixations(rows, to_px, a.dispersion, a.min_dur)
    keys = ["start_ms", "dur_ms", "yaw", "pitch", "n"] + (["x_px", "y_px"] if to_px else [])
    out = video.with_name(video.stem + "-fixations.csv")
    write_csv(out, fx, keys)
    face = sum(r["yaw"] not in ("", None) for r in rows)
    print(
        json.dumps(
            dict(
                info,
                frames_with_face=face,
                fixations=len(fx),
                time_in_fixations_ms=round(sum(f["dur_ms"] for f in fx)),
                calibration=f"{a.calib.name} ({n_cal} points)" if a.calib else "none: angles only",
            ),
            indent=2,
        )
    )
    print(f"written {gaze_csv.name}, {out.name}")


if __name__ == "__main__":
    main()
