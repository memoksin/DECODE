"""Score kkrausse gaze predictions on the four 60 cm pilot blocks against the L2CS control."""

import argparse
import json
from pathlib import Path

import drift
import kkgaze
import maps
import numpy as np
import relative
import transfer
import yaw

VIEW_MM = 600
ARMS = ("L2CS", "gaze-nc", "gaze-nc own", "gaze", "gaze own")


def self_test():
    """Check pseudo-angles, the frame-step jitter and the position error summary."""
    page = (1000, 500)
    percent = np.array([[50.0, 50.0], [80.0, 50.0], [np.nan, np.nan]])
    angles = pseudo_angles(percent, page)
    np.testing.assert_allclose(angles[0], [0, 0])
    np.testing.assert_allclose(angles[1, 0], np.degrees(np.arctan(300 * 0.2 / VIEW_MM)))
    assert np.isnan(angles[2]).all()
    times = np.array([0, 33, 66, 200])
    points = np.array([[50, 50], [51, 50], [51, 50], [90, 50]], float)
    np.testing.assert_allclose(jitter_mm(times, points, page), 1.0)
    event = {"fx": 0.5, "fy": 0.5, "use_from_ms": 0, "offset_ms": 100}
    median, _, outside = position_error(times, points, [event], page)
    # One percent of a 1000 px page is 2 mm; two of three frames are one percent off.
    np.testing.assert_allclose([median, outside], [2.0, 0.0])


def to_mm(percent, page):
    """Screen percent -> mm from the page centre (no mirroring)."""
    return (percent / 100 - 0.5) * np.array(page) * kkgaze.MM_PER_CSS_PX


def pseudo_angles(percent, page):
    """Visual angle of each point at the nominal 60 cm, for an independent I-DT on the model's own output."""
    return np.degrees(np.arctan(to_mm(percent, page) / VIEW_MM))


def jitter_mm(times, points, page):
    """Median frame-to-frame step in mm across valid neighbours at most 80 ms apart."""
    steps = np.linalg.norm(np.diff(to_mm(points, page), axis=0), axis=1)
    close = np.diff(times) <= 80
    return float(np.nanmedian(steps[close]))


def position_error(times, points, tests, page):
    """Median and P95 frame error (mm) and off-screen share (%) over the usable windows of long targets."""
    errors, outside = [], []
    for event in tests:
        inside = (times >= event["use_from_ms"]) & (times < event["offset_ms"])
        target = np.array([100 * event["fx"], 100 * event["fy"]])
        errors.extend(np.linalg.norm(to_mm(points[inside], page) - to_mm(target, page), axis=1))
        outside.extend(((points[inside] < 0) | (points[inside] > 100)).any(axis=1))
    # Missing predictions stay in the off-screen denominator but cannot have an error.
    return float(np.nanmedian(errors)), float(np.nanpercentile(errors, 95)), 100 * float(np.mean(outside))


def load_predictions(trace, model, times):
    """Read one model's per-calibration columns, aligned with the mesh trace timestamps."""
    stem = trace.stem.rsplit("-", 2)[0]
    path = trace.with_name(f"{stem}-kk-{model}.csv")
    table = np.genfromtxt(path, delimiter=",", skip_header=1)
    if len(table) != len(times) or not np.allclose(table[:, 0], times, atol=0.1):
        raise ValueError(f"{path.name} does not match the trace timestamps")
    return table


def block_points(table, events, calibration):
    """Pick the x, y columns predicted with this block's own calibration."""
    starts = [block[0]["onset_ms"] for block in kkgaze.calibration_blocks(events)]
    column = 1 + 4 * starts.index(calibration[0]["onset_ms"])
    return table[:, column : column + 2]


def evaluate(trace):
    """Yield one row of metrics per arm for every 60 cm block of one pilot."""
    data, _, events = yaw.load(trace)
    stem = trace.stem.rsplit("-", 2)[0]
    meta = json.loads((kkgaze.RECORDINGS / f"{stem}.json").read_text())
    page = (meta["screen"]["view_w"], meta["screen"]["view_h"])
    times = data[:, 0]
    tables = {model: load_predictions(trace, model, times) for model in ("gaze-nc", "gaze")}
    for block in relative.blocks(events):
        calibration, tests, _ = block
        labels = np.array(drift.positions(calibration)) * 100
        control = maps.affine(transfer.medians(times, data[:, 1:3], calibration), labels, data[:, 1:3])
        arms = [(control, data)]
        for model in ("gaze-nc", "gaze"):
            points = block_points(tables[model], events, calibration)
            own = data.copy()
            own[:, 1:3] = pseudo_angles(points, page)
            arms += [(points, data), (points, own)]
        rows = []
        for points, boundaries in arms:
            metrics = drift.score(boundaries, points, block)
            extra = [*position_error(times, points, tests, page), jitter_mm(times, points, page)]
            rows.append(np.r_[metrics, extra])
        print(trace.stem, block[1][0]["round"], "long dwell %", np.array(rows)[:, 1].round(3).tolist(), flush=True)
        yield rows


def passes(control, candidate):
    """Apply the preregistered rule to block rows (dwell, hits, pairs, near and far returns)."""
    gain = candidate - control
    return bool(
        gain[:, 1].mean() >= 10
        and gain[:, 1].min() >= -3
        and gain[:, 3].sum() >= 0
        and gain[:, 4].sum() >= 0
        and candidate[:, 5:7].sum() >= 30
    )


def main():
    """Aggregate equally over blocks and apply the preregistered rule."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    relative.check_design(args.traces)
    scores = np.array([rows for trace in args.traces for rows in evaluate(trace)])
    print(
        "arm | coverage dwell % (block mean) | changes hits pairs near far (sum) | error median p95 mm, off %, jitter mm"
    )
    for name, rows in zip(ARMS, scores.transpose(1, 0, 2), strict=True):
        print(name, rows[:, :2].mean(0).round(3), rows[:, 2:7].sum(0), rows[:, 7:].mean(0).round(2))
        print("   dwell by block", rows[:, 1].round(2).tolist())
    for index, name in enumerate(ARMS[1:], 1):
        print(name, "passes", passes(scores[:, 0], scores[:, index]))


if __name__ == "__main__":
    main()
