"""DEC-102: leave-one-out test with the W4A 2020 STA code, per tolerance level and with a selected one.

  tolerance_sweep.py <tsv folder> <code> --out <folder>    e.g. Code_A --out rec/out/w4a
  tolerance_sweep.py --test                                self-check (stdlib only)

The tsv folder holds the DEC-104 converter output. Two results are written:
<code>_tolerances.tsv, one row per tolerance level with the columns of the original study, and
<code>_selected.json, the single result. There the tolerance is chosen per group and per left-out
Developer: the path closest (median similarity) to the training Developers, ties to the higher level.
This rule comes from Eraslan's STA_withToleranceLevel.py; the W4A code itself does not choose.
"""

import argparse
import csv
import json
import sys
from math import ceil
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / folder) for folder in ("dec-63", "dec-109")]

import fast_sta
import sta_w4a
from leave_one_out import AOI_COLUMN, GROUPS, read_developers

DURATION_COLUMN = 5
UNDECIDED = "undecided"
PERCENTS = range(1, 101)
METRICS = ("TP", "Precision", "Recall", "Specificity", "F", "Accuracy", "Error")


def fixations_of(rows: list[str]) -> sta_w4a.Fixations:
    """(AOI letter, duration) per converter row."""
    fixations = []
    for row in rows:
        columns = row.split("\t")
        fixations.append((chr(ord("A") + int(columns[AOI_COLUMN])), int(columns[DURATION_COLUMN])))
    return fixations


class Group:
    """One experience group with its trending paths, each computed once."""

    def __init__(self, developers: dict[str, sta_w4a.Fixations]):
        """Number every Developer's fixations; the numbering does not depend on the others."""
        self.names = list(developers)
        self.numbered = {name: sta_w4a.number_fixations(rows) for name, rows in developers.items()}
        self.sequences = {name: sta_w4a.collapse(aoi for aoi, _ in rows) for name, rows in developers.items()}
        self.cache = {}
        self.similarities = {}

    def path(self, percent: int, left_out: str | None) -> str:
        """Trending path at one tolerance level, without the left-out Developer."""
        readers = [self.numbered[name] for name in self.names if name != left_out]
        needed = percent / 100 * len(readers)
        # reader counts are integers, so levels with the same rounded-up need give the same path
        key = (ceil(needed), left_out)
        if key not in self.cache:
            self.cache[key] = sta_w4a.trending_path(readers, needed)
        return self.cache[key]

    def similarity_to(self, path: str, name: str) -> float:
        """Similarity of a path to one Developer's sequence, computed once."""
        if (path, name) not in self.similarities:
            # the bit-parallel version of dec-109 gives the same value as sta_w4a.similarity, much faster
            self.similarities[path, name] = fast_sta.similarity(path, self.sequences[name])
        return self.similarities[path, name]

    def selected_path(self, left_out: str | None) -> tuple[str, int]:
        """The path closest to the training Developers, and its tolerance in percent."""
        training = [name for name in self.names if name != left_out]
        best_path, best_percent, best_median = "", 0, -1.0
        for percent in PERCENTS:
            path = self.path(percent, left_out)
            middle = median(self.similarity_to(path, name) for name in training)
            if middle >= best_median:
                best_path, best_percent, best_median = path, percent, middle
        return best_path, best_percent


def decide(sequence: str, paths: dict[str, str]) -> str:
    """The group whose path is more similar; a tie is undecided, so group order cannot matter."""
    scores = {group: sta_w4a.similarity(paths[group], sequence) for group in GROUPS}
    first, second = GROUPS
    if scores[first] == scores[second]:
        return UNDECIDED
    return max(scores, key=scores.get)


def leave_one_out(groups: dict[str, Group], choose_path) -> list[tuple[str, str, str]]:
    """Classify every Developer with paths built without them.

    Args:
        groups: group name -> Group.
        choose_path: (group, left-out name or None) -> trending path.

    Returns:
        (developer, true group, predicted group) per Developer.
    """
    results = []
    for true_group in GROUPS:
        for name in groups[true_group].names:
            paths = {}
            for other in GROUPS:
                paths[other] = choose_path(groups[other], name if other == true_group else None)
            predicted = decide(groups[true_group].sequences[name], paths)
            results.append((name, true_group, predicted))
    return results


def group_metrics(results: list[tuple[str, str, str]], group: str) -> list[float]:
    """The seven metrics of the original study for one group, with its zero guards."""
    true_positive = sum(true == group and predicted == group for _, true, predicted in results)
    false_negative = sum(true == group and predicted != group for _, true, predicted in results)
    false_positive = sum(true != group and predicted == group for _, true, predicted in results)
    true_negative = len(results) - true_positive - false_negative - false_positive
    precision = true_positive / (true_positive + false_positive) if true_positive else 0
    recall = true_positive / (true_positive + false_negative) if true_positive else 0
    specificity = true_negative / (true_negative + false_positive) if true_negative else 0
    f_score = 2 * precision * recall / (precision + recall) if precision + recall else 0
    accuracy = (true_positive + true_negative) / len(results) * 100
    return [true_positive, precision, recall, specificity, f_score, accuracy, 100 - accuracy]


def results_at(groups: dict[str, Group], percent: int) -> list[tuple[str, str, str]]:
    """Leave-one-out with the same tolerance level for every path."""

    def fixed_path(group: Group, left_out: str | None) -> str:
        """The group's path at this level."""
        return group.path(percent, left_out)

    return leave_one_out(groups, fixed_path)


def tolerance_table(groups: dict[str, Group]) -> list[str]:
    """Header and one tab-separated row per tolerance level."""
    header = ["Tolerance Level"]
    header += [f"{group}_{metric}" for group in GROUPS for metric in METRICS]
    header += ["correct", "undecided", "total"]
    lines = ["\t".join(header)]
    for percent in PERCENTS:
        results = results_at(groups, percent)
        cells = [percent / 100]
        for group in GROUPS:
            cells += [round(value, 4) for value in group_metrics(results, group)]
        cells.append(sum(true == predicted for _, true, predicted in results))
        cells.append(sum(predicted == UNDECIDED for _, _, predicted in results))
        cells.append(len(results))
        lines.append("\t".join(str(cell) for cell in cells))
    return lines


def selected_result(groups: dict[str, Group]) -> dict:
    """The single result: leave-one-out counts and the two paths built from everyone."""
    results = leave_one_out(groups, lambda group, left_out: group.selected_path(left_out)[0])
    summary = {"correct": {}, "size": {}}
    for group in GROUPS:
        summary["correct"][group] = sum(true == group and predicted == group for _, true, predicted in results)
        summary["size"][group] = len(groups[group].names)
    summary["undecided"] = sum(predicted == UNDECIDED for _, _, predicted in results)
    full = {group: groups[group].selected_path(None) for group in GROUPS}
    summary["paths"] = {group: path for group, (path, _) in full.items()}
    summary["tolerance_percent"] = {group: percent for group, (_, percent) in full.items()}
    summary["predictions"] = [
        {"developer": name, "group": true, "predicted": predicted} for name, true, predicted in results
    ]
    return summary


def write_predictions(path: Path, code: str, predictions: list[dict]) -> None:
    """One row per Developer, in the columns dec-109/significance.py reads."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["code", "method", "developer", "group", "predicted"])
        writer.writeheader()
        writer.writerows({"code": code, "method": "sta", **row} for row in predictions)


def run(folder: Path, code: str, out: Path) -> None:
    """Write both results for one code and print the single one."""
    groups = {}
    for group in GROUPS:
        developers = read_developers(folder / f"{code}_{group}.tsv")[1]
        groups[group] = Group({name: fixations_of(rows) for name, rows in developers.items()})
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{code}_tolerances.tsv").write_text("\n".join(tolerance_table(groups)) + "\n", encoding="utf-8")
    summary = selected_result(groups)
    (out / f"{code}_selected.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_predictions(out / f"{code}_predictions.csv", code, summary["predictions"])
    print(folder.name, code, {key: value for key, value in summary.items() if key != "predictions"})


def self_test() -> None:
    """Check the whole leave-one-out on two clearly different groups (SYNTHETIC)."""
    experienced = [("A", 200), ("E", 200), ("H", 200)]
    novice = [("C", 200), ("B", 200), ("D", 200)]
    groups = {
        "experienced": Group({"E1": experienced, "E2": experienced, "E3": experienced}),
        "novice": Group({"N1": novice, "N2": novice, "N3": novice}),
    }
    summary = selected_result(groups)
    assert summary["correct"] == {"experienced": 3, "novice": 3}, summary
    assert summary["paths"] == {"experienced": "AEH", "novice": "CBD"}, summary
    assert summary["tolerance_percent"] == {"experienced": 100, "novice": 100}, summary
    assert len(tolerance_table(groups)) == 101
    assert decide("X", {"experienced": "A", "novice": "B"}) == UNDECIDED
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?", type=Path, help="folder with the converter TSV files")
    parser.add_argument("code", nargs="?", help="file name prefix, e.g. Code_A")
    parser.add_argument("--out", type=Path, help="folder for the two result files")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    elif args.folder is None or args.code is None or args.out is None:
        parser.error("folder, code and --out are required (or --test)")
    else:
        run(args.folder, args.code, args.out)


if __name__ == "__main__":
    main()
