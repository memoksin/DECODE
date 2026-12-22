"""Measure pose residual transfer with entire target protocols held out."""

import argparse
from pathlib import Path

import maps
import numpy as np
import offline
import transfer
import yaw


def self_test():
    """Exclude every trace of the scoring protocol and recover zero shift at rest."""
    row = np.arange(7, dtype=float)
    other = {"protocol": "other", "training": np.stack([row, row * 2])}
    held = {"protocol": "held", "training": np.stack([row * 10, row * 20])}
    weights = fit([other, held], "held")
    np.testing.assert_allclose(weights, fit([other], "held"))
    np.testing.assert_allclose(np.zeros(5) @ weights, 0)
    try:
        fit([held], "held")
    except ValueError:
        return
    raise AssertionError("Training on the scoring protocol")


def fit(sessions, excluded):
    """Fit on other protocols only, with one vote per reference pose."""
    groups = [s["training"] for s in sessions if s["protocol"] != excluded and len(s["training"])]
    if not groups:
        raise ValueError("No independent training protocol")
    rows = np.vstack(groups)
    if not np.isfinite(rows).all():
        raise ValueError("Missing training features")
    return transfer.ridge(rows[:, :5], rows[:, 5:])


def pose_rows(times, pose, points, moved):
    """Reduce known reference targets to one residual and offset vector per pose."""
    rows = []
    for number in sorted({e["round"] for e in moved}):
        group = [e for e in moved if e["round"] == number]
        labels = np.array([[e["fx"], e["fy"]] for e in group]) * 100
        error = transfer.medians(times, points, group) - labels
        offsets = transfer.medians(times, pose, group)
        rows.append(np.r_[np.median(offsets, 0), np.median(error, 0)])
    return rows


def session(trace):
    """Keep calibration and raw features independent of reference pose summaries."""
    data, initial, events = yaw.load(trace)
    tests = [e for e in events if e["set"] == "eval"]
    protocol = {16: "still", 80: "head", 81: "crossed", 27: "yaw"}[len(tests)]
    moved = [e for e in tests if protocol != "still" and e["move"] != "still"]
    still = [e for e in tests if e not in moved]
    eyes = (data[:, 5:8] + data[:, 8:11]) / 2
    pitch = np.genfromtxt(trace, delimiter=",", skip_header=1, usecols=12)
    raw = np.column_stack([eyes, data[:, 11], pitch])
    pose = raw - np.median(transfer.medians(data[:, 0], raw, initial), 0)
    full = offline.coordinates(data, initial)
    vertical = offline.coordinates(data, initial, "bias")
    vertical[:, 0] = full[:, 0]
    return {
        "name": trace.stem,
        "protocol": protocol,
        "training": pose_rows(data[:, 0], pose, full, moved),
        "still": still,
        "moved": moved,
        "pose": pose,
        "full": full,
        "vertical": vertical,
        "intervals": list(maps.bounds(data)),
    }


def predict(session, weights):
    """Correct valid pose measurements without using test events or test targets."""
    delta = session["pose"] @ weights
    delta[~np.isfinite(delta).all(1)] = 0
    return session["full"] - delta


def evaluate(sessions):
    """Print baseline, vertical-only and protocol transfer with matched dwell denominators."""
    totals = {"still": [], "moved": []}
    for item in sessions:
        corrected = predict(item, fit(sessions, item["protocol"]))
        for key, group in totals.items():
            if not item[key]:
                continue
            rows = []
            for points in (item["full"], item["vertical"], corrected):
                metrics, _ = maps.score(points, item["intervals"], item[key])
                rows.append(metrics)
            group.append(rows)
            print(item["name"], key, np.round(rows, 3).tolist())
    for key, rows in totals.items():
        if rows:
            scores = np.array(rows)
            print(
                key,
                scores[:, :, 0].mean(0),
                scores[:, :, 1:].sum(0),
                "improved",
                (scores[:, :, 0] > scores[:, :1, 0]).sum(0),
            )


def main():
    """Accept exactly one raw mesh or personal trace per recording."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("traces", nargs="*", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    stems = {p.stem.rsplit("-", 2)[0] for p in args.traces}
    if not stems or len(stems) != len(args.traces):
        parser.error("Provide one trace per session")
    evaluate([session(path) for path in args.traces])


if __name__ == "__main__":
    main()
