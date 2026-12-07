"""DEC-84 "magnetic gaze" first test: does removing a learned drift put more fixations in the right 3x3 cell?

  magnetic.py ../dec-39/rec/pilot-X.webm    needs pilot-X-gaze.csv (fixations.py) and pilot-X.json
  magnetic.py --test                        self-check (numpy only)

Snapping a fixation to its nearest cell alone changes nothing on a 3x3 grid: the cell is already the
nearest one. The gain can only come from shifting fixations by a learned drift before the cell lookup.
On a pilot.html recording the true targets are known, so the drift is learned from other eval points:
  raw        no correction (what accuracy.py reports)
  loo        offset = median error of all OTHER eval points (uses later points too, not available live)
  online     offset = median error of the EARLIER eval points only (as if they were re-calibration dots)
STA effect cannot be tested here: a pilot recording has no code reading.
"""

import argparse
import io
import sys
from pathlib import Path

import accuracy
import fixations as fx_mod
import numpy as np


def point_errors(rows):
    """(n, 2) signed error (gaze - target) in screen fractions; rows without a fixation are skipped."""
    return np.array([[row["x"] - row["fx"], row["y"] - row["fy"]] for row in rows if row["n_fix"]])


def corrected_hits(rows, offsets):
    """Number of rows whose mean fixation, minus its offset, lands in the target cell.

    Args:
        rows: accuracy.score_point rows that have fixations, in time order.
        offsets: (n, 2) drift to subtract per row; a NaN row means no correction for that point.
    """
    hits = 0
    for row, offset in zip(rows, offsets, strict=True):
        shift = np.zeros(2) if np.isnan(offset).any() else offset
        hits += accuracy.cell(row["x"] - shift[0], row["y"] - shift[1]) == accuracy.cell(row["fx"], row["fy"])
    return hits


def leave_one_out_offsets(errors):
    """Offset for each point: median error of all other points."""
    count = len(errors)
    return np.array([np.median(np.delete(errors, index, axis=0), axis=0) for index in range(count)])


def online_offsets(errors, min_points=2):
    """Offset for each point: median error of the earlier points; NaN until min_points are seen."""
    offsets = np.full(errors.shape, np.nan)
    for index in range(min_points, len(errors)):
        offsets[index] = np.median(errors[:index], axis=0)
    return offsets


def compare(rows):
    """Hits per method on rows with fixations: {method: hits}, plus the count of scored points."""
    scored = [row for row in rows if row["n_fix"]]
    errors = point_errors(scored)
    no_offsets = np.full(errors.shape, np.nan)
    hits = {
        "raw": corrected_hits(scored, no_offsets),
        "loo": corrected_hits(scored, leave_one_out_offsets(errors)),
        "online": corrected_hits(scored, online_offsets(errors)),
    }
    return hits, len(scored)


def selftest():
    """A constant drift of 0.2 screen height pushes every point out of its cell; both corrections fix it."""
    targets = [(0.5, 0.5), (0.2, 0.2), (0.8, 0.2), (0.2, 0.8), (0.8, 0.8), (0.5, 0.2)]
    rows = [{"n_fix": 1, "fx": fx, "fy": fy, "x": fx, "y": fy + 0.2} for fx, fy in targets]
    hits, scored = compare(rows)
    assert scored == 6
    assert hits["raw"] == 2, hits  # only the bottom-row points stay in their cell (clipped at the edge)
    assert hits["loo"] == 6, hits
    assert hits["online"] == 4, hits  # first two points have no offset yet and miss, as in raw
    rows.append({"n_fix": 0, "fx": 0.5, "fy": 0.5})
    assert compare(rows)[1] == 6
    print("ok")


def main():
    """Command line entry: pilot recording -> printed hit table per method, all eval points and by round."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        return selftest()
    if not args.video:
        parser.error("video path required")
    video = args.video.resolve()
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if not gaze_csv.exists():
        sys.exit(f"missing {gaze_csv.name}: run fixations.py on the video first")
    gaze_rows = fx_mod.read_gaze_csv(gaze_csv)
    events = accuracy.dec39.load_meta(video)["events"]
    to_percent, _ = accuracy.fit_calibration(gaze_rows, events)
    found = fx_mod.fixations(gaze_rows, to_percent)
    eval_rows = accuracy.score(found, events, ("eval",))

    print(f"{video.name}: right 3x3 cell, eval points with a fixation")
    print("| points | scored | raw | loo | online |")
    print("|---|---|---|---|---|")
    groups = [("all eval", eval_rows)] + accuracy.eval_breakdown(eval_rows)
    for label, rows in groups:
        if any(row["n_fix"] for row in rows):
            hits, scored = compare(rows)
            print(f"| {label} | {scored} | {hits['raw']} | {hits['loo']} | {hits['online']} |")


if __name__ == "__main__":
    main()
