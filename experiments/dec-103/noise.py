"""Measure STA classification of held-out Developers under webcam-like fixation noise (DEC-103).

Independent Gaussian noise is added to the fixation centers of the held-out
Developer only. Group paths are built from clean, other-person data (no training
noise), using the DEC-115 reference pipeline. Standard normal draws are reused
across noise levels, so levels differ only by scale.

Run from the repo root: src/analysis/.venv/bin/python experiments/dec-103/noise.py
"""

import argparse
import csv
import sys
from math import log, sqrt
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEC115 = HERE.parent / "dec-115"
DEFAULT_ROOT = DEC115 / "rec" / "peitek"

SEED = 103
REPLICATES = 30
LEVELS_DEG = (0, 1, 1.8, 2.2)  # radial median error in degrees (DEC-101)
DISPERSION = 75
PIXELS_PER_DEGREE = 360 / 6.2  # DEC-101
ABSTAIN = 2


def sigma_px(median_deg):
    """Per-axis sigma in px for a radial median error in degrees.

    The median of a 2-D isotropic Gaussian radius is sigma * sqrt(2 ln 2).
    """
    return median_deg * PIXELS_PER_DEGREE / sqrt(2 * log(2))


def perturb(centers, draws, sigma):
    """Add sigma * draws to fixation (x, y), keeping duration and order.

    Args:
        centers: list of (x, y, duration) tuples; not modified.
        draws: array of shape (len(centers), 2) of standard normal draws.
        sigma: noise scale in px.

    Raises:
        ValueError: if draws does not match the number of centers.
    """
    draws = np.asarray(draws, dtype=float)
    if draws.shape != (len(centers), 2):
        raise ValueError(f"Expected draws of shape {(len(centers), 2)}, got {draws.shape}")
    return [
        (x + sigma * dx, y + sigma * dy, duration) for (x, y, duration), (dx, dy) in zip(centers, draws, strict=True)
    ]


def classify_held_out(reference, sta, path, trends):
    """Classify one held-out path; no training trends (baseline-ineligible) always abstains."""
    if not trends:
        return ABSTAIN
    return reference.classify(sta, path, trends)


def summarize(counts):
    """Return (coverage, balanced accuracy decided, balanced accuracy all) from a 2x3 matrix."""
    counts = np.asarray(counts)
    correct = counts.diagonal()
    decided = counts[:, :2].sum(axis=1)
    total = counts.sum(axis=1)
    coverage = decided.sum() / total.sum()
    balanced_decided = float(np.mean(correct / decided)) if decided.all() else None
    balanced_all = float(np.mean(correct / total))
    return coverage, balanced_decided, balanced_all


def self_test():
    """Check perturbation, sigma conversion and summary arithmetic without data."""
    centers = [(10, 20, 110), (50, 60, 220)]
    draws = np.array([[1.0, -1.0], [0.0, 2.0]])
    assert perturb(centers, draws, 0) == centers
    assert perturb(centers, draws, 3) == [(13, 17, 110), (50, 66, 220)]
    assert perturb([], np.empty((0, 2)), 3) == []
    try:
        perturb(centers, draws[:1], 1)
    except ValueError:
        pass
    else:
        raise AssertionError("mismatched lengths must raise")
    assert sigma_px(0) == 0
    rng = np.random.RandomState(0)
    radius = np.hypot(*rng.standard_normal((2, 200000))) * sigma_px(1.8)
    assert abs(np.median(radius) - 1.8 * PIXELS_PER_DEGREE) < 1
    coverage, decided, everyone = summarize([[3, 1, 1], [1, 2, 1]])
    assert coverage == 7 / 9
    assert abs(decided - np.mean([3 / 4, 2 / 3])) < 1e-12
    assert abs(everyone - np.mean([3 / 5, 2 / 4])) < 1e-12
    assert summarize([[0, 0, 2], [1, 0, 0]])[1] is None


def load_snippet(reference, panel, sta, root, snippet, groups):
    """Return clean models and per-person fixation centers for one snippet."""
    centers, paths = {}, {}
    for pid in groups:
        folder_id = 18 if pid == 19 else pid
        source = root / f"{folder_id:02}{snippet[0]}.csv"
        if source.exists():
            centers[pid] = reference.centers_of(reference.load_window(source), DISPERSION)
            path = reference.shifted_path(centers[pid], panel.PANELS[snippet], [0, 0])
            if len(path) >= 3:
                paths[pid] = path
    missing = sorted(groups.keys() - centers.keys())
    if missing != [9]:
        raise ValueError(f"Expected only participant 09 missing for {snippet}, got {missing}")
    _, models = reference.evaluate(sta, paths, groups)
    return centers, models


def run_snippet(reference, panel, sta, root, snippet, groups, rng, tallies):
    """Add this snippet's held-out decisions to tallies[level] (2x3 matrices)."""
    centers, models = load_snippet(reference, panel, sta, root, snippet, groups)
    print(snippet, "missing", sorted(groups.keys() - centers.keys()), flush=True)
    size = panel.PANELS[snippet]
    for _ in range(REPLICATES):
        # One draw per person and replicate, shared by every level.
        draws = {pid: rng.standard_normal((len(c), 2)) for pid, c in centers.items()}
        for level in LEVELS_DEG:
            for pid, label in groups.items():
                if pid in centers:
                    noisy = perturb(centers[pid], draws[pid], sigma_px(level))
                    path = reference.shifted_path(noisy, size, [0, 0])
                    prediction = classify_held_out(reference, sta, path, models[pid])
                else:
                    prediction = ABSTAIN
                tallies[level][reference.GROUPS.index(label), prediction] += 1


def measure(root):
    """Print pooled 2x3 confusion, coverage and balanced accuracy per noise level."""
    sys.path.insert(0, str(DEC115))
    import panel
    import reference
    import run_sta

    sta = run_sta.load_sta_module(HERE.parents[1] / "local/dec-63/sta/sta-ds/sta-ds-custom-participantbased.py")
    sta.AoINames = list("ABCDEFGHI")
    with (HERE.parents[1] / "src/dataset/code_participants.csv").open() as source:
        rows = list(csv.DictReader(source))
    rng = np.random.RandomState(SEED)
    for snippet in ("LengthOfLast", "Palindrome"):
        groups = {int(row["participant"]): row["group"] for row in rows if row["snippet"] == snippet}
        tallies = {level: np.zeros((2, 3), dtype=int) for level in LEVELS_DEG}
        run_snippet(reference, panel, sta, root, snippet, groups, rng, tallies)
        print(f"seed {SEED}, {REPLICATES} replicates, pooled over replicates")
        print("deg, sigma px, counts [novice, experienced, abstain] by group, coverage, balanced decided, balanced all")
        for level, counts in tallies.items():
            print(level, round(sigma_px(level), 1), counts.tolist(), *summarize(counts), flush=True)


def main():
    """Parse arguments and run the self-check or the measurement."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("root", nargs="?", type=Path, default=DEFAULT_ROOT, help="Peitek code windows")
    args = parser.parse_args()
    if args.test:
        return self_test()
    return measure(args.root)


if __name__ == "__main__":
    main()
