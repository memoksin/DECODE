"""DEC-108: simple baselines for the novice / experienced classification, same test as DEC-102.

  baseline.py <tsv folder>                      accuracy table
  baseline.py <tsv folder> --predictions out.csv   also one row per Developer and method
  baseline.py --test                            self-check (stdlib only)

The folder holds the DEC-104 converter output: <code>_experienced.tsv and <code>_novice.tsv.
Each Developer is left out once; the classifier is built from the others and predicts the
left-out Developer, exactly as in DEC-102, so the tables can be put side by side.

Methods (decided before looking at any result):
  majority      the larger training group. The floor any method has to beat.
  dwell_share   share of the total fixation time spent in each of the 9 cells (order ignored).
  forward_share share of the moves between two different cells that go to a later cell in
                reading order (A, B, C, D ... I), a one-number summary of linear reading.
For the last two, a Developer gets the group whose training mean is closer (Euclidean).
For one number this is a threshold halfway between the two group means. Nothing is tuned.
"""

import argparse
import csv
import itertools
import sys
from collections.abc import Callable
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(EXPERIMENTS / "dec-102"))

from leave_one_out import GROUPS, accuracy_row, read_developers, sequence_of

DURATION_COLUMN = 5
AOI_COLUMN = 6
CELL_COUNT = 9
UNDECIDED = "undecided"

Vector = list[float]
# group name -> Developer -> feature vector
Features = dict[str, dict[str, Vector]]
# a classifier takes the training vectors of each group and one new vector
Classifier = Callable[[dict[str, list[Vector]], Vector], str]
FeatureFunction = Callable[[list[str]], Vector]


def dwell_share(rows: list[str]) -> Vector:
    """Share of the total fixation time in each cell (A to I) for one Developer's rows."""
    totals = [0.0] * CELL_COUNT
    for row in rows:
        cells = row.split("\t")
        totals[int(cells[AOI_COLUMN])] += float(cells[DURATION_COLUMN])
    whole = sum(totals)
    return [total / whole for total in totals]


def forward_share(rows: list[str]) -> Vector:
    """Share of cell-to-cell moves that go to a later cell in reading order, as one number.

    Fixations that stay in the same cell are not moves. A Developer with no move at all
    gets 0.5, the value of an order with no direction.
    """
    sequence = sequence_of(rows)
    forward = 0
    moves = 0
    for current, following in itertools.pairwise(sequence):
        if current == following:
            continue
        moves += 1
        forward += following > current
    return [forward / moves if moves else 0.5]


def mean_vector(vectors: list[Vector]) -> Vector:
    """Mean of equally long vectors, element by element."""
    return [sum(values) / len(values) for values in zip(*vectors, strict=True)]


def squared_distance(first: Vector, second: Vector) -> float:
    """Squared Euclidean distance (the square keeps the same order and needs no root)."""
    return sum((a - b) ** 2 for a, b in zip(first, second, strict=True))


def nearest_mean(training: dict[str, list[Vector]], vector: Vector) -> str:
    """The group whose training mean is closest to the vector (a tie is undecided)."""
    distances = {group: squared_distance(mean_vector(vectors), vector) for group, vectors in training.items()}
    closest = min(distances.values())
    winners = [group for group, distance in distances.items() if distance == closest]
    return winners[0] if len(winners) == 1 else UNDECIDED


def majority_group(training: dict[str, list[Vector]], vector: Vector) -> str:
    """The training group with more Developers; the vector is not looked at."""
    sizes = {group: len(vectors) for group, vectors in training.items()}
    largest = max(sizes.values())
    winners = [group for group, size in sizes.items() if size == largest]
    return winners[0] if len(winners) == 1 else UNDECIDED


def leave_one_out(features: Features, classifier: Classifier) -> list[dict]:
    """Classify every Developer with a classifier built without them.

    Returns:
        One dict per Developer: developer, group, predicted (same keys as DEC-102).
    """
    results = []
    for group in GROUPS:
        for developer, vector in features[group].items():
            training = {}
            for name in GROUPS:
                others = [other for key, other in features[name].items() if key != developer]
                training[name] = others
            results.append({"developer": developer, "group": group, "predicted": classifier(training, vector)})
    return results


def extract_features(groups: dict[str, dict[str, list[str]]], feature: FeatureFunction) -> Features:
    """Feature vector of every Developer in every group."""
    features = {}
    for group, developers in groups.items():
        features[group] = {developer: feature(rows) for developer, rows in developers.items()}
    return features


def methods() -> dict[str, tuple[FeatureFunction, Classifier]]:
    """Name -> (feature function, classifier) in the order of the output table."""
    return {
        "majority": (dwell_share, majority_group),
        "dwell_share": (dwell_share, nearest_mean),
        "forward_share": (forward_share, nearest_mean),
    }


def run(folder: Path, predictions_path: Path | None) -> None:
    """Run every method on every code in the folder and print the accuracy table."""
    files = sorted(folder.glob("*_experienced.tsv"))
    if not files:
        raise SystemExit(f"no *_experienced.tsv in {folder}")
    predictions = []
    print("| Yöntem | Experienced | Novice | Toplam | Kararsız |")
    print("|---|---|---|---|---|")
    for experienced_file in files:
        code = experienced_file.name.removesuffix("_experienced.tsv")
        groups = {
            "experienced": read_developers(experienced_file)[1],
            "novice": read_developers(folder / f"{code}_novice.tsv")[1],
        }
        for name, (feature, classifier) in methods().items():
            results = leave_one_out(extract_features(groups, feature), classifier)
            print(accuracy_row(name, results))
            predictions.extend({"code": code, "method": name, **result} for result in results)
    if predictions_path is not None:
        write_predictions(predictions_path, predictions)


def write_predictions(path: Path, rows: list[dict]) -> None:
    """Write one row per code, method and Developer (the input of the DEC-109 tests)."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["code", "method", "developer", "group", "predicted"])
        writer.writeheader()
        writer.writerows(rows)


def self_test() -> int:
    """Check the two features, the two classifiers and the leave-one-out split."""

    def make_row(developer: str, aoi: int, duration: int = 100) -> str:
        """A converter row with only the Developer, duration and AOI columns filled."""
        return "\t".join([developer, "0", "0", "0", "0", str(duration), str(aoi)])

    rows = [make_row("E1", 0, 300), make_row("E1", 4, 100)]
    assert dwell_share(rows) == [0.75, 0, 0, 0, 0.25, 0, 0, 0, 0]
    # A to B is forward, B to A is back, the repeated B is not a move
    assert forward_share([make_row("E1", 0), make_row("E1", 1), make_row("E1", 1), make_row("E1", 0)]) == [0.5]
    assert forward_share([make_row("E1", 3)]) == [0.5]
    assert forward_share([make_row("E1", 0), make_row("E1", 8)]) == [1.0]

    training = {"experienced": [[1.0], [0.5]], "novice": [[0.25], [0.25]]}
    assert nearest_mean(training, [0.6]) == "experienced"
    assert nearest_mean(training, [0.4]) == "novice"
    # the means are 0.75 and 0.25, and 0.5 is exactly halfway (these numbers are exact in binary)
    assert nearest_mean(training, [0.5]) == UNDECIDED
    assert majority_group({"experienced": [[0.0]] * 3, "novice": [[0.0]] * 2}, [0.0]) == "experienced"
    assert majority_group({"experienced": [[0.0]] * 2, "novice": [[0.0]] * 2}, [0.0]) == UNDECIDED

    features = {
        "experienced": {"E1": [0.9], "E2": [0.8]},
        "novice": {"N1": [0.1], "N2": [0.2]},
    }
    results = leave_one_out(features, nearest_mean)
    assert [result["predicted"] for result in results] == ["experienced", "experienced", "novice", "novice"]
    assert accuracy_row("x", results) == "| x | 2/2 (100.0%) | 2/2 (100.0%) | 4/4 (100.0%) | 0 |"
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?", type=Path, help="folder with the converter TSV files")
    parser.add_argument("--predictions", type=Path, help="CSV with the prediction for every Developer and method")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.folder is None:
        parser.error("a folder is required (or --test)")
    run(args.folder, args.predictions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
