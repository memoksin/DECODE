"""Score DEC-115 stream variants with strict screen bounds and independent targets."""

import argparse
from pathlib import Path

import anchors
import compare
import numpy as np
import online


def self_test():
    """Check axis order, gap isolation and screen coordinates."""
    eyes = np.array([[0, 0, 60], [0, 0, 60]])
    rays = project(np.array([[0, 45], [-45, 0]]), eyes)
    np.testing.assert_allclose(rays, [[-60, 0], [0, 60]], atol=1e-8)
    rows = [{"t_ms": t, "yaw": 0, "pitch": 0} for t in (0, 33, 66, 200, 233, 266)]
    assert not split_fixations(rows)
    assert len(split_fixations(rows + [{"t_ms": 302, "yaw": 0, "pitch": 0}])) == 1
    assert anchors.strict_cell(110, 50) is None
    iris = np.array([[0, 0, 0.2, 1, 1, 0], [1, 1, 0, 0, 0, 0.2]])
    check_prospective()
    np.testing.assert_allclose(weighted_iris(iris, np.array([0.2, 0.2])), np.zeros((2, 2)))


def check_prospective():
    """Require independent calibration and scoring targets for a new pilot."""
    group = [{"set": "anchor", "fx": x, "fy": y} for x in (0.1, 0.9) for y in (0.1, 0.9)]
    group.append({"set": "eval", "fx": 0.5, "fy": 0.5})
    verify_order(group)
    for invalid in (group[::-1], group[:4] + [dict(group[0], set="eval")]):
        try:
            verify_order(invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid temporal or spatial holdout accepted")


def verify_order(group):
    """Reject reordered anchors, repeated positions or an empty test set."""
    kinds = [event["set"] for event in group]
    positions = {(event["fx"], event["fy"]) for event in group}
    if len(group) <= 4 or kinds[:4] != ["anchor"] * 4 or "anchor" in kinds[4:] or len(positions) != len(group):
        raise ValueError("Invalid anchor holdout")


def project(angles, eyes):
    """Undo the L2CS Pipeline output swap before converting to camera rays."""
    return compare.ray_plane_points(eyes, compare.gaze_direction(angles[:, 1], angles[:, 0]))


def split_fixations(rows):
    """Reset both smoothing and I-DT after lost tracking or a >80 ms timestamp gap."""
    fixes = []
    segment = []
    for row in rows:
        if row["yaw"] == "" or (segment and float(row["t_ms"]) - float(segment[-1]["t_ms"]) > 80):
            fixes.extend(compare.fx_mod.fixations(segment))
            segment = []
        if row["yaw"] != "":
            segment.append(row)
    return fixes + compare.fx_mod.fixations(segment)


def read_stream(video, method):
    """Read the complete stream only, refusing partial benchmarks."""
    if method == "original":
        return compare.read_frames(video)
    directory = Path(__file__).parent / "rec"
    matches = list(directory.glob(f"{video.stem}-{method}-*.csv"))
    if not matches:
        raise FileNotFoundError(f"Run stream.py for {video.stem} first")
    data = np.genfromtxt(max(matches, key=lambda path: int(path.stem.split("-")[-1])), delimiter=",", skip_header=1)
    events = compare.dec39.load_meta(video)["events"]
    if data[-1, 0] < max(event["offset_ms"] for event in events) - 100:
        raise ValueError("Recording stops before the last target")
    frames = {"t_ms": data[:, 0], "angles": data[:, 1:3]}
    if method == "reuse":
        reference = compare.read_frames(video)
        np.testing.assert_allclose(data[:, 0], reference["t_ms"], atol=1)
        frames["eye"] = reference["eye"]
    if method == "mesh":
        frames["eye"] = (data[:, 5:8] + data[:, 8:11]) / 2
        frames["iris"] = data[:, 14:20]
    frames["ok"] = np.isfinite(frames["angles"]).all(1) & np.isfinite(frames["eye"]).all(1)
    return frames


def variants(angles, eyes):
    """Compare the historical projection, corrected axes and depth-only compensation."""
    return {
        "A": angles,
        "C": compare.ray_plane_points(eyes, compare.gaze_direction(*angles.T)),
        "axes": project(angles, eyes),
        "depth": project(angles, eyes * [0, 0, 1]),
    }


def weighted_iris(iris, reference):
    """Combine independent iris offsets using relative opening as a visibility proxy."""
    weights = np.clip(iris[:, [2, 5]] / np.maximum(reference, 1e-6), 0, 1)
    weights[weights.sum(1) == 0] = 1
    return (weights[:, :1] * iris[:, :2] + weights[:, 1:] * iris[:, 3:5]) / weights.sum(1, keepdims=True)


def mappings(frames, events, found):
    """Train only on first-round calibration, applying each map to fixation means."""
    calibration = [event for event in events if event["set"] == "calib" and event["round"] == 1]
    indices, targets = compare.calib_frames(frames, calibration)
    if len(indices) < 60:
        raise ValueError("Too few valid calibration frames")
    angles, eyes = compare.fixation_means(frames, found)
    inputs = variants(frames["angles"][indices], frames["eye"][indices])
    features = variants(angles, eyes)
    if "iris" in frames:
        reference = np.median(frames["iris"][indices][:, [2, 5]], axis=0)
        iris = weighted_iris(frames["iris"], reference)
        inputs["iris"] = iris[indices]
        features["iris"], _ = compare.fixation_means(dict(frames, angles=iris), found)
    results = {}
    for name, values in inputs.items():
        results[name] = compare.dec39.fit(values, targets)(features[name])
        linear = anchors.affine(values, targets)
        if linear is not None:
            results[name + "-linear"] = linear(features[name], None)
    if "iris" in results:
        results["fusion"] = (results["A"] + results["iris"]) / 2
    return results


def adapt(events, found, angles, baseline):
    """Evaluate four anchors per pose, using historical corners only for retrospective analysis."""
    prospective = any(event["set"] == "anchor" for event in events)
    results = {"base": [], "offset": [], "local": []}
    truth = []
    for pose in range(2, 6):
        group = [event for event in events if event["round"] == pose and event["set"] in ("eval", "anchor")]
        if not group:
            continue
        targets = np.array([[event["fx"], event["fy"]] for event in group]) * 100
        known = (
            np.array([event["set"] == "anchor" for event in group]) if prospective else (abs(targets - 50) > 40).all(1)
        )
        if known.sum() != 4 or (prospective and not known[:4].all()):
            raise ValueError("Expected four calibration targets before evaluation")
        means = anchors.target_means(group, found, angles)
        estimates = anchors.target_means(group, found, baseline)
        mapping = anchors.affine(means[known], targets[known]) if np.isfinite(means[known]).all() else None
        local = mapping(means, None) if mapping else np.full_like(means, np.nan)
        offset = np.median(targets[known] - estimates[known], axis=0)
        truth.extend(targets[~known])
        results["base"].extend(estimates[~known])
        results["offset"].extend(estimates[~known] + offset)
        results["local"].extend(local[~known])
    if truth:
        print("prospective" if prospective else "retrospective")
        for name, points in results.items():
            anchors.report(name, np.array(points), np.array(truth))


def score_online(frames, events):
    """Report causal point medians, per-frame accuracy and displacement detection."""
    tracker = online.Adaptive(events)
    initial = [event for event in events if event["set"] == "calib" and event["round"] == 1]
    direct = online.Tracker(initial)
    control = online.Adaptive(initial) if any(event["set"] == "anchor" for event in events) else None
    estimates = np.full((len(frames["t_ms"]), 2), np.nan)
    changed = np.zeros(len(estimates), dtype=bool)
    fixed = np.full_like(estimates, np.nan)
    without_anchors = np.full_like(estimates, np.nan)
    for index, stamp in enumerate(frames["t_ms"]):
        angles = frames["angles"][index] if frames["ok"][index] else ("", "")
        position, changed[index] = tracker.update(stamp, *angles, frames["eye"][index])
        reference = direct.update(stamp, *angles)
        if reference is not None:
            fixed[index] = reference[:2]
        if control is not None:
            fallback, _ = control.update(stamp, *angles, frames["eye"][index])
            if fallback is not None:
                without_anchors[index] = fallback[:2]
        if position is not None:
            estimates[index] = position[:2]
    moving = any(event["round"] > 2 for event in events)
    for pose in (False, True):
        group = [event for event in events if event["set"] == "eval" and (moving and event["round"] > 1) == pose]
        if group:
            score_group("fixed", group, frames["t_ms"], fixed, changed)
            if control is not None:
                score_group("no anchors", group, frames["t_ms"], without_anchors, changed)
            score_group("adaptive", group, frames["t_ms"], estimates, changed)


def score_group(label, group, times, estimates, changed):
    """Require displacement for a majority of samples to flag a target window."""
    medians = []
    flags = hits = total = 0
    targets = np.array([[event["fx"], event["fy"]] for event in group]) * 100
    for event, target in zip(group, targets, strict=True):
        inside = (times >= event["use_from_ms"]) & (times < event["offset_ms"])
        points = estimates[inside]
        valid = points[np.isfinite(points).all(axis=1)]
        medians.append(np.median(valid, axis=0) if len(valid) else [np.nan, np.nan])
        flags += int(changed[inside].sum() > len(points) / 2)
        cell = anchors.strict_cell(*target)
        hits += sum(anchors.strict_cell(*point) == cell for point in valid)
        total += len(points)
    anchors.report(f"online {label} flags={flags} frames={hits}/{total}", np.array(medians), targets)


def evaluate(video, method, blink):
    """Report stable and changed poses separately. Never silently omit a missing target."""
    frames = read_stream(video, method)
    meta = compare.dec39.load_meta(video)
    events = meta["events"]
    if meta.get("aborted"):
        raise ValueError("Pilot aborted")
    if meta.get("mode") == "anchors":
        for pose in range(2, 6):
            group = [event for event in events if event["round"] == pose]
            verify_order(group)
            if len(group) != 20 or group[3]["offset_ms"] > group[4]["use_from_ms"]:
                raise ValueError("Incomplete or overlapping anchor protocol")
    if blink:
        opening = frames["iris"][:, [2, 5]]
        indices, _ = compare.calib_frames(frames, [event for event in events if event["round"] == 1])
        frames["ok"] &= (opening >= 0.6 * np.nanmedian(opening[indices], axis=0)).any(1)
    score_online(frames, events)
    rows = [
        {"t_ms": stamp, "yaw": yaw if valid else "", "pitch": pitch}
        for stamp, (yaw, pitch), valid in zip(frames["t_ms"], frames["angles"], frames["ok"], strict=True)
    ]
    found = split_fixations(rows)
    print(video.stem, method, "blink", blink, "valid", frames["ok"].sum(), "fixations", len(found))
    predictions = mappings(frames, events, found)
    moving = any(event["round"] > 2 for event in events)
    for changed in (False, True):
        group = [event for event in events if event["set"] == "eval" and (moving and event["round"] > 1) == changed]
        if group:
            targets = np.array([[event["fx"], event["fy"]] for event in group]) * 100
            for name, points in predictions.items():
                anchors.report(name, anchors.target_means(group, found, points), targets)
    if moving:
        angles, _ = compare.fixation_means(frames, found)
        adapt(events, found, angles, predictions["A"])


def main():
    """Compare one extraction method across pilot files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", nargs="*", type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--method", choices=["original", "mesh", "reuse"], default="original")
    parser.add_argument("--blink", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.videos or (args.blink and args.method != "mesh"):
        parser.error("Provide pilot videos. Blink rejection requires mesh.")
    for video in args.videos:
        evaluate(video, args.method, args.blink)


if __name__ == "__main__":
    main()
