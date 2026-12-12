"""Audit a held-out personal stream and replay shorter calibration windows."""

import argparse
from pathlib import Path

import anchors
import compare
import evaluate
import numpy as np
import transfer


def self_test():
    """Exclude later samples without changing fixation delay or evaluation timestamps."""
    times = np.arange(0, 4100, 100)
    windows = [{"onset_ms": start, "use_from_ms": start + 500, "offset_ms": start + 2000} for start in (0, 2000)]
    timed, keep = shorten(times, windows)
    assert timed[1]["offset_ms"] == 3000
    assert windows[1]["offset_ms"] == 4000
    np.testing.assert_array_equal(times[keep], np.r_[0:1000:100, 2000:3000:100, 4000])
    assert hits(np.array([[50, 50], [101, 50], [np.nan, 0]]), np.full((3, 2), 50)).tolist() == [True, False, False]


def shorten(times, windows):
    """Keep the first second per target and preserve all other recorded timestamps."""
    keep = np.ones(len(times), dtype=bool)
    timed = []
    for event in windows:
        end = event["onset_ms"] + 1000
        if not event["use_from_ms"] < end <= event["offset_ms"]:
            raise ValueError("Expected a usable first second")
        keep &= (times < end) | (times >= event["offset_ms"])
        timed.append(dict(event, offset_ms=end))
    return timed, keep


def hits(points, targets):
    """Count missing and off-screen estimates as misses."""
    return np.array(
        [
            anchors.strict_cell(*point) == anchors.strict_cell(*target)
            for point, target in zip(points, targets, strict=True)
        ]
    )


def replay(data, initial, weights):
    """Reconstruct both predictions without reading saved estimates or test labels."""
    times = data[:, 0]
    control, flags = transfer.baseline({"times": times, "data": data, "initial": initial})
    personal = transfer.Personal(initial, weights)
    points = control.copy()
    for index, row in enumerate(data):
        sample = row[:20] if np.isfinite(row[1:3]).all() else None
        prediction = personal.update(row[0], sample, flags[index], None)
        if prediction is not None:
            points[index] = prediction[:2]
    return control, flags, points


def report(group, data, result):
    """Compare the same windows and measure pose from estimated eye depth and head yaw."""
    control, flags, points = result
    times = data[:, 0]
    targets = np.array([[event["fx"], event["fy"]] for event in group]) * 100
    depth = (data[:, 7] + data[:, 10]) / 2
    pose = transfer.medians(times, np.column_stack([depth, data[:, 11]]), group)
    moves = sorted({event["move"] for event in group})
    print(moves, len(group), "depth/yaw", np.round(np.nanmedian(pose, axis=0), 2))
    paired = []
    for name, estimates in (("control", control), ("personal", points)):
        evaluate.score_group(name, group, times, estimates, flags)
        paired.append(hits(transfer.medians(times, estimates, group), targets))
    print("gained/lost", sum(paired[1] & ~paired[0]), sum(paired[0] & ~paired[1]))


def verify(data, events, weights):
    """Check training provenance by matching every saved prediction and pose flag."""
    initial = [event for event in events if event["set"] == "calib" and event["round"] == 1]
    tests = [event for event in events if event["set"] == "eval"]
    if [sum(event["round"] == i for event in tests) for i in range(1, 6)] != [16] * 5:
        raise ValueError("Expected five complete rounds")
    if data[-1, 0] < tests[-1]["offset_ms"] - 100 or np.any(np.diff(data[:, 0]) <= 0):
        raise ValueError("Incomplete or unordered replay")
    result = replay(data, initial, weights)
    np.testing.assert_array_equal(result[1], data[:, -1])
    np.testing.assert_allclose(result[2], data[:, 20:22], equal_nan=True)
    warm = data[10:, 3]
    print(
        "first/mean/p95/p99/max/late/total",
        data[0, 3],
        warm.mean(),
        np.percentile(warm, [95, 99]),
        warm.max(),
        sum(warm > 1000 / 30),
        len(warm),
    )
    for pose in range(1, 6):
        report([event for event in tests if event["round"] == pose], data, result)
    moving = [event for event in tests if event["round"] > 1]
    report(moving, data, result)
    report([event for event in moving if event["round"] != 5], data, result)
    print("First 200 usable milliseconds")
    report([dict(event, offset_ms=event["use_from_ms"] + 200) for event in moving], data, result)
    print("One second per calibration target")
    timed, keep = shorten(data[:, 0], initial)
    short = replay(data[keep], timed, weights)
    report([event for event in tests if event["round"] == 1], data[keep], short)
    report(moving, data[keep], short)


def main():
    """Require a separate held-out head session and its personal trace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", nargs="?", type=Path)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--train", nargs="+", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace or not args.video or not args.train:
        parser.error("Provide trace video --train previous-videos")
    if args.video.stem in {video.stem for video in args.train}:
        parser.error("Test recording cannot be used for training")
    meta = compare.dec39.load_meta(args.video)
    data = np.genfromtxt(args.trace, delimiter=",", skip_header=1)
    if (
        meta.get("mode") != "head"
        or meta.get("aborted")
        or args.trace.name != f"{args.video.stem}-personal-{len(data)}.csv"
    ):
        parser.error("Expected matching complete head recording")
    weights = transfer.fit_sessions([transfer.session(video) for video in args.train], slice(None))
    verify(data, meta["events"], weights)


if __name__ == "__main__":
    main()
