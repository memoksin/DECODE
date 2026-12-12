"""Compare the kkrausse gaze models with L2CS and the equal ensemble on the 31 scored EOTT participants."""

import argparse
import json
from pathlib import Path

import anchors
import eott
import external
import jitter
import kkgaze
import numpy as np
import panel

# EOTT does not record physical screen sizes; use the demo's nominal CSS millimetre (2.54 / 96 cm per px).
NOMINAL_MM_PER_PX = 25.4 / 96
ARMS = ("L2CS", "ensemble", "model")


def self_test():
    """Check dot construction from clicks and the person-level decision rule."""
    size = np.array([1440, 900])
    dots = click_dots([(1000.0, np.array([10.0, 10.0])), (2000.0, np.array([50.0, 90.0]))], size)
    assert [dot["grid"] for dot in dots] == [0, 7]
    np.testing.assert_allclose(dots[0]["moment"], 900)
    np.testing.assert_allclose(dots[1]["mm"], [0, 0.4 * 900 * NOMINAL_MM_PER_PX])
    ensemble = np.tile([75, 50, 10.0], (31, 1))
    model = ensemble + [0, 6, -1]
    assert passes(ensemble, model)
    worse = model.copy()
    worse[:16, 1] = 49
    assert not passes(ensemble, worse)
    assert not passes(ensemble, model - [3, 0, 0])


def click_dots(clicks, size):
    """Calibration dots from the last click per cell: the frame 100 ms before the click, labels in mm."""
    dots = []
    for stamp, target in clicks:
        position = target[None] * size / 100
        mm = kkgaze.page_to_mm(position, size, NOMINAL_MM_PER_PX)[0]
        dots.append({"grid": anchors.strict_cell(*target), "moment": stamp - 100, "mm": mm})
    return dots


def predict(model, folder, person, initial, size):
    """Predict the final task video in screen percent, calibrated with the first task's clicks only."""
    geometry = model.info["window"]
    times, windows = kkgaze.windows_of(folder / f"{person}-start.webm", geometry, 0)
    found = np.array([window is not None for window in windows])
    clicks = eott.last_clicks(times[:, None], initial, size, True)
    context, reference = kkgaze.build_context(model, times, windows, found, click_dots(clicks, size))
    times, windows = kkgaze.windows_of(folder / f"{person}-final.webm", geometry, 0)
    points = np.full((len(times), 2), np.nan)
    for index, window in enumerate(windows):
        if window is not None:
            gaze = model.run(*window, context, reference)[0]
            points[index] = kkgaze.mm_to_page(gaze[None], size, NOMINAL_MM_PER_PX)[0] / size * 100
    return np.c_[times, points]


def cached(model, folder, person, initial, size):
    """Reuse saved per-frame predictions; the model run is the slow step."""
    path = folder / f"{person}-final-kk-{model.info['name']}.csv"
    if not path.exists():
        np.savetxt(path, predict(model, folder, person, initial, size), delimiter=",", fmt="%.4f")
    return np.loadtxt(path, delimiter=",")


def participant(model, folder, person, size):
    """Score the three arms on the same end-aligned Tobii samples, as external.py does."""
    initial, final = external.tasks(folder, person)
    times, (control, average) = external.predict(folder, person, initial, size)
    data = eott.collapse(cached(model, folder, person, initial, size))
    if not np.allclose(data[:, 0], times, atol=0.01):
        raise ValueError(f"{person}: model and L2CS timestamps differ")
    points = jitter.stabilize(times, data[:, 1:], data[:, 1:])[0]
    start, stop = eott.recording(final, "start"), eott.recording(final, "stop")
    samples = eott.reference(folder / f"{person}-tobii.txt", start, stop)
    truth = eott.match(times + (stop - times[-1]), samples)
    rows = []
    for arm in (control, average, points):
        coverage, agreement, error = eott.score(times, arm, truth, size)[1:4]
        residual = panel.errors(arm, truth)
        cells = [panel.sensitivity(residual, shape)[2] for shape in panel.PANELS.values()]
        rows.append([coverage, agreement, 100 * error / np.linalg.norm(size), *cells])
    return np.array(rows)


def passes(ensemble, candidate):
    """Preregistered rule on person rows of coverage, agreement and normalized error."""
    gain = candidate - ensemble
    return bool(
        gain[:, 1].mean() >= 5
        and (gain[:, 1] > 0).sum() > len(gain) / 2
        and gain[:, 2].mean() < 0
        and gain[:, 0].mean() >= -2
    )


def main():
    """Score every participant panel.py scores and print person-mean results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--model", default="gaze-nc", choices=["gaze-nc", "gaze"])
    parser.add_argument("--provider", default="CPUExecutionProvider", help="or mps (Apple GPU, kkmps.py)")
    parser.add_argument("--threads", type=int, default=0)
    parser.add_argument("root", nargs="?", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.root:
        parser.error("Provide the DEC-115 rec directory")
    model = kkgaze.GazeModel(kkgaze.MODELS / args.model, [args.provider], args.threads)
    sizes = json.loads((args.root / "external" / "people.json").read_text())
    results, names = [], []
    for person in eott.DEVELOPMENT + eott.TEST + external.roster():
        folder = args.root / ("external" if person in sizes else "eott")
        size = np.array(sizes.get(person, (1440, 900) if person in eott.LAPTOP else (1920, 1200)))
        try:
            results.append(participant(model, folder, person, size))
        except ValueError as error:
            print(person, "unscored", error, flush=True)
            continue
        names.append(person)
        print(person, "agreement % L2CS / ensemble / model", results[-1][:, 1].round(2), flush=True)
    if len(results) != 31:
        raise ValueError("Expected the same 31 participants")
    scores = np.array(results)
    print("columns: coverage %, 3x3 agreement %, median error / diagonal %, joint half-cell % display / A / B")
    for index, name in enumerate(ARMS):
        print(name, scores[:, index].mean(0).round(3))
    gain = scores[:, 2, 1] - scores[:, 1, 1]
    print("model > ensemble in", (gain > 0).sum(), "of 31; passes", passes(scores[:, 1, :3], scores[:, 2, :3]))


if __name__ == "__main__":
    main()
