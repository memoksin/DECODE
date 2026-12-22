"""Align EOTT webcam estimates with held-out Tobii samples, without test-time fitting."""

import argparse
import json
from pathlib import Path

import anchors
import jitter
import numpy as np

LAPTOP = {"p01", "p07", "p24", "p02", "p14", "p29", "p47", "p28", "p53"}
DEVELOPMENT = ["p01", "p07", "p24", "p06", "p08", "p17"]
TEST = ["p02", "p14", "p29", "p47", "p28", "p53", "p10", "p12", "p16", "p20"]


def self_test():
    """Reject invalid references, test matching tolerance and preserve missing estimates."""
    log = [{"type": "recording start", "epoch": 10}, {"type": "recording stop", "epoch": 1510}]
    assert origin_ms(log, 1000, True) == 510
    assert origin_ms(log, 1000, False) == 10
    windows = np.array([[0, 0, 0], [0, 0, 2990], [1, 0, 3000], [1, 0, 6000]])
    stamps = np.array([0, 750, 2249, 2250, 3000, 4000, 5500])
    np.testing.assert_equal(interiors(stamps, windows), [-1, 0, 0, -1, -1, 1, -1])
    assert not set(DEVELOPMENT) & set(TEST)
    samples = np.array([[10, 0, 0], [20, 50, 50], [40, 100, 100]])
    result = match(np.array([0, 19, 30, 65, 66]), samples)
    np.testing.assert_equal(result[:4], [[0, 0], [50, 50], [50, 50], [100, 100]])
    assert np.isnan(result[4]).all()
    np.testing.assert_equal(collapse(np.array([[0, 1, 2], [0, 3, 4], [40, 0, 0]])), [[0, 2, 3], [40, 0, 0]])
    reference = np.array([[50, 50], [50, 50], [50, 50], [120, 10]])
    points = np.array([[50, 50], [110, 50], [np.nan, np.nan], [120, 10]])
    result = score(np.arange(4), points, reference, (100, 100))
    np.testing.assert_allclose(result[:4], [75, 100 / 3, 100 / 3, 30])


def match(times, samples):
    """Match the closest valid binocular timestamp, favoring the earlier in ties."""
    right = np.minimum(np.searchsorted(samples[:, 0], times), len(samples) - 1)
    left = np.maximum(0, right - 1)
    index = np.where(abs(times - samples[left, 0]) <= abs(times - samples[right, 0]), left, right)
    result = samples[index, 1:].astype(float)
    result[abs(samples[index, 0] - times) > 25] = np.nan
    return result


def collapse(data):
    """Give each distinct WebM timestamp one vote despite duplicated PTS."""
    times, first, counts = np.unique(data[:, 0], return_index=True, return_counts=True)
    if np.any(np.diff(data[:, 0]) < 0):
        raise ValueError("Nonmonotonic trace")
    result = data[first].copy()
    for index in np.flatnonzero(counts > 1):
        block = data[first[index] : first[index] + counts[index], 1:]
        valid = np.isfinite(block).all(1)
        if valid.any():
            result[index, 1:] = np.median(block[valid], 0)
    assert len(result) == len(times)
    return result


def reference(path, start, stop):
    """Average valid eyes in normalized display coordinates, never filtering by prediction."""
    samples = []
    with path.open() as source:
        for line in source:
            record = json.loads(line)
            stamp = record["true_time"] * 1000
            # The P28 log ends in a partial record well after the task.
            if stamp > stop + 100:
                break
            if stamp < start - 100:
                continue
            eyes = []
            for side in ("left", "right"):
                point = record[f"{side}_gaze_point_on_display_area"]
                if record[f"{side}_gaze_point_validity"] == 1 and np.isfinite(point).all():
                    eyes.append(point)
            if eyes:
                samples.append([stamp, *np.mean(eyes, axis=0) * 100])
    if not samples:
        raise ValueError("No matching Tobii data")
    return np.array(sorted(samples), dtype=float)


def score(times, points, truth, size):
    """Report reference match, coverage, hit rate, median error and movement P95."""
    expected = jitter.cells(truth)
    actual = jitter.cells(points)
    valid = expected >= 0
    if not valid.any():
        raise ValueError("No on-screen references")
    delta = (points[valid] - truth[valid]) * size / 100
    step = np.linalg.norm(np.diff(points, axis=0) * size / 100, axis=1)
    return np.array(
        [
            100 * valid.mean(),
            100 * (actual[valid] >= 0).mean(),
            100 * (actual[valid] == expected[valid]).mean(),
            np.nanmedian(np.linalg.norm(delta, axis=1)),
            np.nanpercentile(step[np.diff(times) <= 80], 95),
        ]
    )


def origin_ms(events, last, end_aligned):
    """Anchor a video to its recorded stop or start without optimizing gaze scores."""
    if end_aligned:
        return recording(events, "stop") - last
    return recording(events, "start")


def last_clicks(data, events, size, end_aligned):
    """Return one last click per cell on the local video clock."""
    origin = origin_ms(events, data[-1, 0], end_aligned)
    clicks = {}
    for event in events:
        if event.get("type") == "mouseclick":
            target = np.array([event["screenX"], event["screenY"]]) * 100 / size
            cell = anchors.strict_cell(*target)
            if cell is not None:
                clicks[cell] = event["epoch"] - origin, target
    if len(clicks) != 9:
        raise ValueError(f"Only {len(clicks)} calibration cells")
    return list(clicks.values())


def calibration(data, events, size, end_aligned):
    """Fit one affine map from the last click in each initial grid cell."""
    centers, labels = [], []
    for stamp, target in last_clicks(data, events, size, end_aligned):
        mask = (data[:, 0] >= stamp - 200) & (data[:, 0] < stamp) & np.isfinite(data[:, 1:]).all(1)
        if not mask.any():
            raise ValueError("Missing pre-click frames")
        centers.append(np.median(data[mask, 1:], 0))
        labels.append(target)
    mapping = anchors.affine(np.array(centers), np.array(labels))
    if mapping is None:
        raise ValueError("Singular calibration")
    return mapping


def recording(events, action):
    """Reject ambiguous task logs instead of guessing the corresponding recording."""
    stamps = [event["epoch"] for event in events if event.get("type") == f"recording {action}"]
    if len(stamps) != 1:
        raise ValueError(f"Found {len(stamps)} recording {action} events")
    return stamps[0]


def interiors(stamps, locations):
    """Use only the interior of each fixed display, excluding both transitions."""
    changes = np.any(np.diff(locations[:, :2], axis=0) != 0, axis=1)
    edges = np.r_[locations[0, 2], locations[1:, 2][changes], locations[-1, 2]]
    groups = np.full(len(stamps), -1)
    for index, start in enumerate(edges[:-1]):
        groups[(stamps >= start + 750) & (stamps < edges[index + 1] - 750)] = index
    return groups


def stationary(times, stamps, locations, arms, truth, size):
    """Compare step P95 on identical camera-clock pairs and report cell agreement."""
    groups = interiors(stamps, locations)
    target = jitter.cells(truth)
    active = (groups >= 0) & (target >= 0)
    valid = active & np.isfinite(arms[0]).all(1)
    pairs = valid[:-1] & valid[1:] & (groups[:-1] == groups[1:]) & (np.diff(times) <= 80)
    if not pairs.any():
        raise ValueError("No matching stationary samples")
    steps = []
    hits = []
    for points in (truth, *arms):
        delta = np.diff(points, axis=0)[pairs] * size / 100
        steps.append(np.percentile(np.linalg.norm(delta, axis=1), 95))
        hits.append(100 * np.mean(jitter.cells(points)[active] == target[active]))
    return np.array([pairs.sum(), *steps, *hits[1:]])


def evaluate(folder, person, end_aligned, fixed=False):
    """Fit only on initial clicks and evaluate both clock alignments on the final task."""
    size = (1440, 900) if person in LAPTOP else (1920, 1200)
    events = json.loads((folder / f"{person}-events.json").read_text())
    initial = [e for e in events if e.get("webpage") == "/study/dot_test.htm"]
    final = [e for e in events if e.get("webpage") == "/study/dot_test_final.htm"]
    start, stop = recording(final, "start"), recording(final, "stop")
    calibration_data = collapse(np.loadtxt(folder / f"{person}-start.csv", delimiter=","))
    mapping = calibration(calibration_data, initial, size, end_aligned)
    data = collapse(np.loadtxt(folder / f"{person}-final.csv", delimiter=","))
    times, angles = data[:, 0], data[:, 1:]
    raw = mapping(angles, None)
    arms = [raw, *jitter.stabilize(times, angles, raw)]
    samples = reference(folder / f"{person}-tobii.txt", start, stop)
    results = []
    if fixed:
        locations = np.loadtxt(folder / f"{person}-locations.tsv", skiprows=1)
    for offset in (start, stop - times[-1]):
        truth = match(times + offset, samples)
        if fixed:
            results.append(stationary(times, times + offset, locations, arms, truth, size))
        else:
            results.append([score(times, points, truth, size) for points in arms])
    print(
        person, len(times), "clock delta ms", round(stop - start - times[-1]), np.round(results, 2).tolist(), flush=True
    )
    return np.array(results)


def main():
    """Summarize people equally, retaining a count of non-evaluable sessions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--held-out", action="store_true")
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--end-aligned", action="store_true", help="Anchor the calibration task to recording stop")
    parser.add_argument("--fixed", action="store_true", help="Compare paired steps inside stationary target windows")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.folder:
        parser.error("Provide the local EOTT folder")
    people = TEST if args.held_out else DEVELOPMENT
    results = []
    for person in people:
        try:
            results.append(evaluate(args.folder, person, args.end_aligned, args.fixed))
        except ValueError as error:
            print(person, "unscored", error)
    if not results:
        raise ValueError("No evaluable sessions")
    if args.fixed:
        print("pairs, step P95 (Tobii, raw, median, wide, short), webcam hit rates")
        print(np.mean(results, axis=0).round(3))
        return
    print(len(results), "of", len(people), "reference %, inside %, correct %, error px, step P95 px")
    print(np.mean(results, axis=0).round(3))
    primary = int(args.end_aligned)
    for arm in (2, 3):
        print("improved hits", arm, np.sum([row[primary, arm, 2] > row[primary, 1, 2] for row in results]))


if __name__ == "__main__":
    main()
