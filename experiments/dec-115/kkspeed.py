"""Measure gaze-nc costs separately from replaying the four-block accuracy comparison."""

import argparse
import json
import time
from pathlib import Path

import drift
import kkgaze
import kkscore
import numpy as np
import relative
import yaw


def self_test():
    """Never carry across a missing face or a timestamp gap."""
    values = np.array([[1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [np.nan, np.nan], [11, 12]])
    replay = half_rate(np.array([0, 50, 80, 131, 160, 190, 220]), values)
    np.testing.assert_allclose(replay[1], values[0])
    assert np.isnan(replay[[3, 5]]).all()
    np.testing.assert_allclose(replay[::2], values[::2])


def half_rate(times, points):
    """Reuse an even frame once, only for a detected adjacent face within 50 ms."""
    replay = points.copy()
    odd = np.arange(1, len(times), 2)
    valid = np.isfinite(points[odd]).all(1) & (times[odd] - times[odd - 1] <= 50)
    replay[odd] = np.nan
    replay[odd[valid]] = points[odd[valid] - 1]
    return replay


def blocks(trace):
    """Keep the original L2CS fixation intervals for all three variants."""
    data, _, events = yaw.load(trace)
    table = kkscore.load_predictions(trace, "gaze-nc", data[:, 0])
    first = table[:, 1:3]
    skipped = half_rate(data[:, 0], first)
    for block in relative.blocks(events):
        own = kkscore.block_points(table, events, block[0])
        yield [drift.score(data, points, block) for points in (own, first, skipped)]


def benchmark(video):
    """Time only model calls on the first 120 drift frames with two or one contexts."""
    meta = json.loads(video.with_suffix(".json").read_text())
    page = (meta["screen"]["view_w"], meta["screen"]["view_h"])
    model = kkgaze.GazeModel(kkgaze.MODELS / "gaze-nc", ["CPUExecutionProvider"], 4)
    times, windows = kkgaze.windows_of(video, model.info["window"], 0)
    found = np.array([window is not None for window in windows])
    dots = [kkgaze.pilot_dots(block, page) for block in kkgaze.calibration_blocks(meta["events"])]
    if meta["mode"] != "drift" or len(dots) != 2 or len(times) < 120:
        raise ValueError("Expected the two-block drift pilot")
    contexts = [kkgaze.build_context(model, times, windows, found, group) for group in dots]
    for stride in (1, 2):
        start = time.perf_counter()
        count = 0
        for window in windows[:120:stride]:
            if window is None:
                continue
            for context, reference in contexts[: 2 // stride]:
                gaze = model.run(*window, context, reference)[0]
                if not np.isfinite(gaze).all():
                    raise ValueError("Nonfinite gaze")
                count += 1
        print("stride", stride, "calls", count, "seconds", time.perf_counter() - start)


def main():
    """Report each decision metric or run the isolated CPU benchmark."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("traces", type=Path, nargs="*")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.benchmark:
        return benchmark(args.benchmark)
    relative.check_design(args.traces)
    results = np.array([row for trace in args.traces for row in blocks(trace)])
    for name, rows in zip(("own", "first", "first-half"), results.transpose(1, 0, 2), strict=True):
        loss = results[:, 0, 1] - rows[:, 1]
        returns = rows[:, 5:7].sum()
        print(
            name,
            rows[:, 1].round(3),
            rows[:, 1].mean(),
            returns,
            "quality",
            loss.mean() <= 2 and loss.max() <= 5 and returns >= 36,
        )


if __name__ == "__main__":
    main()
