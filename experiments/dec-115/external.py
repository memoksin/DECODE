"""Validate the locked screen average on untouched EOTT participants."""

import argparse
import json
from pathlib import Path

import binocular
import eott
import jitter
import numpy as np


def self_test():
    """Check all progression boundaries and subject-level paired sampling."""
    base = np.tile([90, 75, 50, 10, 30], (20, 1))
    improved = base.astype(float)
    improved[:, 1] -= 1
    improved[:12, 2] += 5
    improved[:, 3] -= 0.5
    assert passes(base, improved)
    assert not passes(base[:19], improved[:19])
    for column, change in [(1, -0.01), (2, -0.01), (3, 0.01)]:
        worse = improved.copy()
        worse[0, column] += change
        assert not passes(base, worse)
    improved[:, 2] = 50
    improved[:10, 2] = 60
    assert not passes(base, improved)
    np.testing.assert_equal(interval(base[:, 2], base[:, 2] + 4), [4, 4])
    assert not set(roster()) & set(eott.DEVELOPMENT + eott.TEST)
    assert len(roster()) == 35


def roster():
    """Name the entire independent cohort before any exclusions."""
    numbers = (
        13,
        15,
        18,
        19,
        23,
        25,
        27,
        31,
        33,
        34,
        35,
        37,
        38,
        39,
        40,
        41,
        42,
        44,
        45,
        46,
        48,
        50,
        51,
        52,
        54,
        55,
        56,
        57,
        58,
        59,
        60,
        61,
        62,
        63,
        64,
    )
    return [f"p{number:02d}" for number in numbers]


def passes(control, average):
    """Apply the registered criteria to unrounded, equally weighted participant rows."""
    return bool(
        len(control) >= 20
        and np.mean(average[:, 2] - control[:, 2]) >= 3
        and np.mean(average[:, 2] > control[:, 2]) > 0.5
        and average[:, 3].mean() <= 0.95 * control[:, 3].mean()
        and np.mean(average[:, 1] - control[:, 1]) >= -1
    )


def interval(control, average):
    """Resample pairs of participants, never individual frames."""
    delta = average - control
    generator = np.random.default_rng(115)
    draws = generator.choice(delta, size=(10000, len(delta)), replace=True)
    return np.percentile(draws.mean(1), [2.5, 97.5])


def tasks(folder, person):
    """Validate metadata before checking for videos or derived features."""
    events = json.loads((folder / f"{person}-events.json").read_text())
    initial = [e for e in events if e["webpage"] == "/study/dot_test.htm"]
    final = [e for e in events if e["webpage"] == "/study/dot_test_final.htm"]
    for task in (initial, final):
        if eott.recording(task, "start") >= eott.recording(task, "stop"):
            raise ValueError("Invalid clock")
    if eott.recording(initial, "stop") >= eott.recording(final, "start"):
        raise ValueError("Overlapping calibration and evaluation")
    if person in ("p37", "p38", "p39") and not (folder / f"{person}-final.webm").exists():
        raise ValueError("No final video in source archive")
    return initial, final


def predict(folder, person, initial, size):
    """Use only the initial clicks to fit both affine maps; never use Tobii for fitting."""
    face, eyes = binocular.traces(folder, f"{person}-start")
    control_map = eott.calibration(face, initial, size, True)
    eye_map = eott.calibration(eyes, initial, size, True)
    face, eyes = binocular.traces(folder, f"{person}-final")
    control = control_map(face[:, 1:], None)
    average = binocular.combine(control, eye_map(eyes[:, 1:], None))
    times = face[:, 0]
    # The first return value is the same centered median in both arms.
    return times, [jitter.stabilize(times, points, points)[0] for points in (control, average)]


def evaluate(folder, person, size):
    """Compare final timestamps against Tobii under both clock conventions."""
    initial, final = tasks(folder, person)
    times, variants = predict(folder, person, initial, size)
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    reference = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    scores = []
    for offset in (stop - times[-1], start):
        truth = eott.match(times + offset, reference)
        rows = np.array([eott.score(times, points, truth, size) for points in variants])
        rows[:, 3] *= 100 / np.linalg.norm(size)
        scores.append(rows)
    return np.array(scores)


def report(scores):
    """Print the primary decision and paired confidence intervals in percentage points."""
    for name, rows in zip(("stop", "start"), scores.transpose(1, 0, 2, 3), strict=True):
        print(name, "reference %, inside %, agreement %, error % diagonal, step P95 px")
        print(rows.mean(0).round(4))
        control, average = rows[:, 0], rows[:, 1]
        print("wins", np.sum(average[:, 2] > control[:, 2]), "of", len(rows))
        for column in (1, 2, 3):
            difference = np.mean(average[:, column] - control[:, column])
            print(column, round(difference, 4), interval(control[:, column], average[:, column]).round(4))
    print("primary passed", passes(scores[:, 0, 0], scores[:, 0, 1]))


def main():
    """Require the locked 35-person roster, accounting for every unscored participant."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.folder:
        parser.error("Provide the independent EOTT directory")
    sizes = json.loads((args.folder / "people.json").read_text())
    if sorted(sizes) != roster():
        raise ValueError("Unexpected validation roster")
    results = []
    for person in roster():
        try:
            scores = evaluate(args.folder, person, sizes[person])
        except ValueError as error:
            print(person, "unscored", error)
        else:
            print(person, scores[0, :, :4].round(3).tolist(), flush=True)
            results.append(scores)
    if not results:
        raise ValueError("No valid sessions")
    report(np.array(results))


if __name__ == "__main__":
    main()
