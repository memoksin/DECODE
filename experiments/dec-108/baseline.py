"""DEC-108: does STA separate novice and experienced readers better than simple methods without STA?

  baseline.py rec/out/fixations.csv [--exclude P24,P42,P60]
  baseline.py --test                             self-check (stdlib only, no STA needed)

Both baselines use the same fixations, 3x3 AOI grid and leave-one-out split as STA (DEC-102).
They have no setting to tune and were fixed before the first run:
  dwell    share of fixation time per AOI. The reader gets the group whose mean profile is closer
           (sum of absolute differences). It ignores the order of the AOIs, which STA uses.
  forward  share of AOI changes that go forward in reading order (A to I). The reader gets the group
           whose mean is closer.
A tie, or a sequence without AOI changes for "forward", is "undecided" and counts as incorrect.
"""

import argparse
import sys
from collections.abc import Callable
from functools import cache
from itertools import pairwise
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / folder) for folder in ("dec-68", "dec-104")]

import convert
import fast_sta
from compare import UNDECIDED, classify

CODE_NAME = "Code A"
IMAGE_SIZE = (747, 435)  # LengthOfLast.png, DEC-87
# DEC-104: gaze above the image is dropped, or counted in the top row up to 100 px
VARIANTS = {"A dropped": 0, "B top row": 100}
CELLS = convert.N**2
GROUPS = ("experienced", "novice")

# One Developer: (duration in ms, AOI index) per merged fixation, in time order
Visits = list[tuple[int, int]]
Groups = dict[str, dict[str, Visits]]
Classifier = Callable[[Groups], dict[str, str]]


def dwell_profile(visits: Visits) -> list[float]:
    """Share of the total fixation time spent in each AOI."""
    totals = [0] * CELLS
    for duration, aoi in visits:
        totals[aoi] += duration
    return [total / sum(totals) for total in totals]


def forward_share(visits: Visits) -> list[float] | None:
    """Share of AOI changes to a later AOI in reading order, None without any change."""
    cells = [aoi for _, aoi in visits]
    changes = [after > before for before, after in pairwise(cells) if after != before]
    return [sum(changes) / len(changes)] if changes else None


def nearest_group(feature: list[float] | None, training: dict[str, list[list[float]]]) -> str:
    """Group whose mean feature is closer to this one."""
    if feature is None:
        return UNDECIDED
    distances = {}
    for group, members in training.items():
        centre = [mean(column) for column in zip(*members, strict=True)]
        distances[group] = sum(abs(value - other) for value, other in zip(feature, centre, strict=True))
    novice, experienced = distances["novice"], distances["experienced"]
    if novice == experienced:
        return UNDECIDED
    return "novice" if novice < experienced else "experienced"


def centroid_classifier(feature_of: Callable[[Visits], list[float] | None]) -> Classifier:
    """Leave-one-out classifier that compares a feature with the two group means."""

    def predict(groups: Groups) -> dict[str, str]:
        """Predict every Developer from group means that do not contain that Developer."""
        features = {
            group: {developer: feature_of(visits) for developer, visits in members.items()}
            for group, members in groups.items()
        }
        predictions = {}
        for members in features.values():
            for developer, feature in members.items():
                training = {
                    group: [value for name, value in others.items() if name != developer and value is not None]
                    for group, others in features.items()
                }
                predictions[developer] = nearest_group(feature, training)
        return predictions

    return predict


def sta_classifier(groups: Groups) -> dict[str, str]:
    """DEC-102's leave-one-out STA classification, with the faster path builder of fast_sta.py."""
    numbered = {
        group: {name: fast_sta.number_visits(visits) for name, visits in members.items()}
        for group, members in groups.items()
    }
    sequences = {
        group: {name: fast_sta.sequence_of(visits) for name, visits in members.items()}
        for group, members in groups.items()
    }

    @cache
    def path_without(group: str, left_out: str | None) -> str:
        """Trending path of a group; None keeps every reader."""
        names = [name for name in groups[group] if name != left_out]
        return fast_sta.best_path([numbered[group][name] for name in names], [sequences[group][name] for name in names])

    predictions = {}
    for group, members in groups.items():
        for name in members:
            paths = {other: path_without(other, name if other == group else None) for other in groups}
            predictions[name] = classify(sequences[group][name], paths["novice"], paths["experienced"])[0]
    return predictions


METHODS: dict[str, Classifier] = {
    "STA": sta_classifier,
    "dwell": centroid_classifier(dwell_profile),
    "forward": centroid_classifier(forward_share),
}


def load_groups(fixations: list[dict], snap_top: int, excluded: set[str]) -> Groups:
    """Merged AOI visits per group and Developer, made by DEC-104's converter."""
    kept = [row for row in fixations if row["developer"] not in excluded]
    records, _ = convert.convert(kept, {CODE_NAME: IMAGE_SIZE}, merge=True, snap_top=snap_top)
    groups = {group: {} for group in GROUPS}
    for (_, group), visits in records.items():
        for developer, duration, aoi in visits:
            groups[group].setdefault(developer, []).append((duration, aoi))
    return groups


def score(groups: Groups, predictions: dict[str, str]) -> dict:
    """Correct answers per group and in total, balanced accuracy and undecided count."""
    correct = {group: sum(predictions[name] == group for name in members) for group, members in groups.items()}
    return {
        **correct,
        "total": sum(correct.values()),
        "readers": sum(map(len, groups.values())),
        "balanced": mean(correct[group] / len(groups[group]) for group in groups),
        "undecided": sum(value == UNDECIDED for value in predictions.values()),
    }


def table_row(variant: str, method: str, groups: Groups, result: dict) -> str:
    """One Markdown row of the comparison table."""
    cells = [variant, method]
    cells += [f"{result[group]}/{len(groups[group])}" for group in GROUPS]
    cells.append(f"{result['total']}/{result['readers']} ({100 * result['total'] / result['readers']:.1f}%)")
    cells += [f"{100 * result['balanced']:.1f}%", str(result["undecided"])]
    return "| " + " | ".join(cells) + " |"


def run(fixations_path: Path, excluded: set[str]) -> None:
    """Print the comparison table."""
    fixations = convert.read_fixations(fixations_path)
    print("| Variant | Method | Experienced | Novice | Total | Balanced | Undecided |\n|---|---|---|---|---|---|---|")
    for variant, snap_top in VARIANTS.items():
        groups = load_groups(fixations, snap_top, excluded)
        for method, predict in METHODS.items():
            print(table_row(variant, method, groups, score(groups, predict(groups))))


def self_test() -> None:
    """Check both features, ties, the held-out split and the score on made-up data (SYNTHETIC)."""
    assert dwell_profile([(100, 0), (300, 4)])[:5] == [0.25, 0, 0, 0, 0.75]
    assert forward_share([(1, 0), (1, 1), (1, 0), (1, 4)]) == [2 / 3]
    assert forward_share([(1, 0)]) is None
    assert nearest_group([0.5], {"novice": [[0.0]], "experienced": [[1.0]]}) == UNDECIDED
    assert nearest_group(None, {"novice": [[0.0]], "experienced": [[1.0]]}) == UNDECIDED
    groups = {
        "experienced": {"E1": [(100, 0)], "E2": [(100, 0)]},
        # N2 looks experienced; it would only come out as novice if its own profile were in the training mean
        "novice": {"N1": [(100, 8)], "N2": [(60, 0), (40, 8)]},
    }
    predictions = centroid_classifier(dwell_profile)(groups)
    assert predictions == {"E1": "experienced", "E2": "experienced", "N1": "novice", "N2": "experienced"}
    assert sta_classifier(groups)["N2"] == UNDECIDED  # AI is as close to A as to I
    result = score(groups, predictions)
    assert (result["total"], result["balanced"], result["undecided"]) == (3, 0.75, 0)
    rows = [
        {"developer": "E1", "code": CODE_NAME, "group": "experienced", "x": "10", "y": y, "duration_ms": "100"}
        for y in ("-50", "10")
    ]
    assert load_groups(rows, 0, set())["experienced"] == {"E1": [(100, 0)]}
    assert load_groups(rows, 100, set())["experienced"] == {"E1": [(200, 0)]}
    assert load_groups(rows, 0, {"E1"})["experienced"] == {}
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fixations", nargs="?", type=Path, help="CSV from DEC-104 batch_fixations.py")
    parser.add_argument("--exclude", default="", help="Developer ids to leave out, e.g. P24,P42,P60")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
        return
    if args.fixations is None:
        parser.error("give a fixations file (or --test)")
    run(args.fixations, set(filter(None, args.exclude.split(","))))


if __name__ == "__main__":
    main()
