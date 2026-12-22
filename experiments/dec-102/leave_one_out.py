"""DEC-102: leave-one-out test of the novice / experienced classification, one row per code.

  leave_one_out.py <tsv folder> --sta <sta-ds-custom-participantbased.py>
  leave_one_out.py <tsv folder> --sta <...> --predictions out.csv   also one row per Developer
  leave_one_out.py --test                       self-check (stdlib only, no STA needed)

The folder holds the DEC-104 converter output: <code>_experienced.tsv and <code>_novice.tsv.
Each Developer is left out once. Both trending paths are built from the others with STA
(DEC-67), then the left-out sequence is classified by string matching (DEC-68).
"""

import argparse
import csv
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(EXPERIMENTS / "dec-63"))
sys.path.insert(0, str(EXPERIMENTS / "dec-68"))

from compare import UNDECIDED, classify
from run_sta import load_sta_module, result_sort_key

GROUPS = ("experienced", "novice")
DEVELOPER_COLUMN = 0
AOI_COLUMN = 6

# A path builder takes the TSV rows of each training Developer and returns a trending path
PathBuilder = Callable[[dict[str, list[str]]], str]


def read_developers(tsv_path: Path) -> tuple[str, dict[str, list[str]]]:
    """Read one converter file.

    Returns:
        The header line, and the rows of each Developer in file order.
    """
    lines = tsv_path.read_text(encoding="utf-8").splitlines()
    developers = {}
    for line in lines[1:]:
        developer = line.split("\t")[DEVELOPER_COLUMN]
        developers.setdefault(developer, []).append(line)
    return lines[0], developers


def sequence_of(rows: list[str]) -> str:
    """AOI letters of one Developer's rows (0 = A)."""
    return "".join(chr(ord("A") + int(row.split("\t")[AOI_COLUMN])) for row in rows)


def sta_path_builder(sta_script: Path, header: str) -> PathBuilder:
    """Make a path builder that runs STA-DS, trying every tolerance level as DEC-63 does."""
    stads = load_sta_module(sta_script)

    def build(developers: dict[str, list[str]]) -> str:
        """Trending path of the given Developers."""
        lines = [header]
        for rows in developers.values():
            lines.extend(rows)
        with tempfile.TemporaryDirectory() as tmp:
            data_path = Path(tmp) / "training.tsv"
            # STA-DS fails on a trailing empty line, so no final newline
            data_path.write_text("\n".join(lines), encoding="utf-8")
            sequences = stads.getPaths(str(data_path))
        strings = stads.getStringSequences(sequences)
        results = []
        for percent in range(int(stads.minToleranceLevelForOptimisation * 100), 100):
            level = percent / 100
            # STA changes its input, so every level gets a fresh copy
            copied = {key: [list(step) for step in value] for key, value in sequences.items()}
            path = stads.STA(copied, level)
            results.append([path, stads.computeSimilarity(strings, path), level])
        results.sort(key=result_sort_key, reverse=True)
        return "".join(results[0][0])

    return build


def leave_one_out(groups: dict[str, dict[str, list[str]]], build_path: PathBuilder) -> list[dict]:
    """Classify every Developer with trending paths built without them.

    Args:
        groups: group name -> Developer -> TSV rows.
        build_path: turns the training Developers of one group into a trending path.

    Returns:
        One dict per Developer: developer, group, predicted.
    """
    results = []
    for group in GROUPS:
        for developer, rows in groups[group].items():
            paths = {}
            for name in GROUPS:
                training = dict(groups[name])
                if name == group:
                    del training[developer]
                paths[name] = build_path(training)
            predicted = classify(sequence_of(rows), paths["novice"], paths["experienced"])[0]
            results.append({"developer": developer, "group": group, "predicted": predicted})
    return results


def accuracy_row(code: str, results: list[dict]) -> str:
    """One Markdown table row: correct / total per group and overall."""
    cells = [code]
    for group in GROUPS:
        members = [result for result in results if result["group"] == group]
        correct = sum(result["predicted"] == group for result in members)
        cells.append(f"{correct}/{len(members)} ({100 * correct / len(members):.1f}%)")
    correct = sum(result["predicted"] == result["group"] for result in results)
    undecided = sum(result["predicted"] == UNDECIDED for result in results)
    cells.append(f"{correct}/{len(results)} ({100 * correct / len(results):.1f}%)")
    cells.append(str(undecided))
    return "| " + " | ".join(cells) + " |"


def write_predictions(path: Path, rows: list[dict]) -> None:
    """Write one row per code and Developer, in the same columns as the DEC-108 baselines."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["code", "method", "developer", "group", "predicted"])
        writer.writeheader()
        writer.writerows(rows)


def run(folder: Path, sta_script: Path, predictions_path: Path | None = None) -> None:
    """Run the test for every code in the folder and print the accuracy table."""
    files = sorted(folder.glob("*_experienced.tsv"))
    if not files:
        raise SystemExit(f"no *_experienced.tsv in {folder}")
    print("| Kod | Experienced | Novice | Toplam | Kararsız |")
    print("|---|---|---|---|---|")
    predictions = []
    for experienced_file in files:
        code = experienced_file.name.removesuffix("_experienced.tsv")
        header, experienced = read_developers(experienced_file)
        novice = read_developers(folder / f"{code}_novice.tsv")[1]
        if len(experienced) < 2 or len(novice) < 2:
            raise SystemExit(f"{code}: each group needs at least 2 Developers")
        groups = {"experienced": experienced, "novice": novice}
        results = leave_one_out(groups, sta_path_builder(sta_script, header))
        print(accuracy_row(code, results))
        predictions.extend({"code": code, "method": "sta", **result} for result in results)
    if predictions_path is not None:
        write_predictions(predictions_path, predictions)


def self_test() -> int:
    """Check reading, the leave-one-out split and the table row without STA."""

    def make_row(developer: str, aoi: int) -> str:
        """A converter row with only the Developer and AOI columns filled."""
        return "\t".join([developer, "0", "0", "0", "0", "200", str(aoi)])

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "x.tsv"
        path.write_text("\n".join(["header", make_row("E1", 0), make_row("E1", 4)]), encoding="utf-8")
        header, developers = read_developers(path)
    assert header == "header" and sequence_of(developers["E1"]) == "AE"

    groups = {
        "experienced": {"E1": [make_row("E1", 0)], "E2": [make_row("E2", 0)]},
        "novice": {"N1": [make_row("N1", 1)], "N2": [make_row("N2", 1)]},
    }
    training_sets = []

    def first_sequence(developers: dict[str, list[str]]) -> str:
        """Stand-in for STA: the first training Developer's sequence."""
        training_sets.append(sorted(developers))
        return sequence_of(next(iter(developers.values())))

    results = leave_one_out(groups, first_sequence)
    assert [result["predicted"] for result in results] == ["experienced", "experienced", "novice", "novice"]
    # the first fold leaves E1 out of the experienced paths only
    assert training_sets[:2] == [["E2"], ["N1", "N2"]], training_sets
    assert accuracy_row("A", results) == "| A | 2/2 (100.0%) | 2/2 (100.0%) | 4/4 (100.0%) | 0 |"
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?", type=Path, help="folder with the converter TSV files")
    parser.add_argument("--sta", type=Path, help="path to sta-ds-custom-participantbased.py")
    parser.add_argument("--predictions", type=Path, help="CSV with the prediction for every Developer")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.folder is None or args.sta is None:
        parser.error("a folder and --sta are required (or --test)")
    run(args.folder, args.sta, args.predictions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
