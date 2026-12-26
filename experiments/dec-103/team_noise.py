"""Repeat the DEC-103 experiment with the DEC-102 leave-one-out runner."""

import argparse
import csv
import sys
from pathlib import Path

import noise
import numpy as np


def frozen_builder(clean, build):
    """Use only the training identities chosen by DEC-102, always with clean coordinates."""
    cache = {}

    def frozen(rows):
        """Cache the path for one training roster across all noise levels."""
        ids = tuple(rows)
        if ids not in cache:
            cache[ids] = build({pid: clean[pid] for pid in ids})
        return cache[ids]

    return frozen


def self_test():
    """Check exclusion, clean input and caching with no external STA checkout."""
    calls = []

    def record(rows):
        """Return the input for inspection."""
        calls.append(rows)
        return rows

    build = frozen_builder({1: ["A"], 2: ["B"], 3: ["C"]}, record)
    assert build({1: ["X"], 2: ["Y"]}) == {1: ["A"], 2: ["B"]}
    assert build({1: [], 2: []}) == calls[0]
    assert len(calls) == 1
    assert build({2: ["Z"]}) == {2: ["B"]}


def convert(reference, pid, path):
    """Convert letter and duration pairs to the team's TSV rows without a header."""
    cells = [(ord(letter) - ord("A"), duration) for letter, duration in path]
    return reference.to_aoi.sta_lines({str(pid): cells})[1:]


def read_centers(reference, groups, snippet):
    """Recover the same Peitek windows as the reference experiment."""
    centers = {}
    for pid in groups:
        if pid == 9:
            continue
        folder = 18 if pid == 19 else pid
        source = noise.DEFAULT_ROOT / f"{folder:02}{snippet[0]}.csv"
        centers[pid] = reference.centers_of(reference.load_window(source), noise.DISPERSION)
    return centers


def measure(reference, runner, snippet, groups, rng, builder):
    """Pool repeated DEC-102 decisions for one snippet, retaining abstentions."""
    centers = read_centers(reference, groups, snippet)
    size = reference.panel.PANELS[snippet]

    def rows(pid, points):
        """Map perturbed coordinates before dropping out-of-panel fixations."""
        return convert(reference, pid, reference.shifted_path(points, size, [0, 0]))

    clean = {pid: rows(pid, points) for pid, points in centers.items()}
    build = frozen_builder(clean, builder)
    totals = {level: np.zeros((2, 3), int) for level in noise.LEVELS_DEG}
    labels = (*reference.GROUPS, runner.UNDECIDED)
    for _ in range(noise.REPLICATES):
        draws = {pid: rng.standard_normal((len(points), 2)) for pid, points in centers.items()}
        for level, counts in totals.items():
            data = {group: {} for group in runner.GROUPS}
            for pid, points in centers.items():
                if len(clean[pid]) >= 3:
                    noisy = noise.perturb(points, draws[pid], noise.sigma_px(level))
                    data[groups[pid]][pid] = rows(pid, noisy)
            results = runner.leave_one_out(data, build)
            predictions = {result["developer"]: result["predicted"] for result in results}
            for pid, group in groups.items():
                label = predictions[pid] if len(data[group].get(pid, [])) >= 3 else runner.UNDECIDED
                counts[reference.GROUPS.index(group), labels.index(label)] += 1
    for level, counts in totals.items():
        assert counts.sum() == noise.REPLICATES * len(groups)
        print(snippet, level, counts.tolist(), noise.summarize(counts), flush=True)


def main():
    """Load both pipelines from their respective checkouts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("experiments", nargs="?", type=Path, default=noise.HERE.parent)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not (args.experiments / "dec-102/leave_one_out.py").is_file():
        parser.error("Provide the experiments directory containing DEC-102, DEC-68 and DEC-63")
    sys.path.insert(0, str(noise.DEC115))
    import reference

    # DEC-115 and DEC-68 both import a local module named compare.
    sys.modules.pop("compare", None)
    sys.path.insert(0, str(args.experiments.resolve() / "dec-102"))
    import leave_one_out

    sta = noise.HERE.parents[1] / "local/dec-63/sta/sta-ds/sta-ds-custom-participantbased.py"
    builder = leave_one_out.sta_path_builder(sta, reference.to_aoi.sta_lines({})[0])
    with (noise.HERE.parents[1] / "src/dataset/code_participants.csv").open() as source:
        roster = list(csv.DictReader(source))
    rng = np.random.RandomState(noise.SEED)
    for snippet in ("LengthOfLast", "Palindrome"):
        groups = {int(row["participant"]): row["group"] for row in roster if row["snippet"] == snippet}
        measure(reference, leave_one_out, snippet, groups, rng, builder)


if __name__ == "__main__":
    main()
