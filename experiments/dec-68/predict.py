"""DEC-68: save the two trending paths to a file, then classify a new Developer with them.

  predict.py --save <tsv folder> --sta <sta-ds-custom-participantbased.py>   run STA once, write the paths
  predict.py ABACBADEDB                     classify an AOI sequence, print JSON
  predict.py --tsv one_developer.tsv        classify every Developer in a STA-DS input file (DEC-66 output)
  predict.py --test                         self-check (stdlib only, no STA needed)

The paths file (default: trending_paths.json next to this script) is what an application reads,
so STA runs only when the dataset changes and not for every new Developer.
The TSV folder holds the DEC-104 converter output: <code>_experienced.tsv and <code>_novice.tsv.
"""

import argparse
import itertools
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-102"))

from compare import classify
from leave_one_out import GROUPS, read_developers, sequence_of, sta_path_builder

PATHS_FILE = HERE / "trending_paths.json"
AOI_LETTERS = "ABCDEFGHI"
SOURCE = "Derived from Peitek et al. (2022) eye-tracking data, https://doi.org/10.17605/OSF.IO/4HJBD, CC BY 4.0"


def merge_repeats(sequence: str) -> str:
    """Collapse runs of one cell ("AABA" -> "ABA"), as the DEC-104 files behind the paths do."""
    return "".join(letter for letter, _ in itertools.groupby(sequence))


def save_paths(folder: Path, sta_script: Path, code: str, out: Path) -> dict:
    """Build both trending paths from all Developers of one code and write them to a JSON file."""
    paths = {}
    developer_counts = {}
    for group in GROUPS:
        header, developers = read_developers(folder / f"{code}_{group}.tsv")
        paths[group] = sta_path_builder(sta_script, header)(developers)
        developer_counts[group] = len(developers)
    data = {"code": code, "grid": "3x3", "paths": paths, "developers": developer_counts, "source": SOURCE}
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return data


def predict(sequence: str, data: dict) -> dict:
    """Classify one AOI sequence with the saved paths.

    Args:
        sequence: AOI letters A-I in viewing order.
        data: content of the paths file.

    Returns:
        The label ("novice", "experienced" or "undecided") and the similarity to both paths in percent.

    Raises:
        ValueError: the sequence is empty or has a letter outside the 3x3 grid.
    """
    sequence = sequence.upper()
    if not sequence or set(sequence) - set(AOI_LETTERS):
        raise ValueError(f"sequence must use the letters {AOI_LETTERS}, got {sequence!r}")
    merged = merge_repeats(sequence)
    label, novice, experienced = classify(merged, data["paths"]["novice"], data["paths"]["experienced"])
    return {
        "code": data["code"],
        "prediction": label,
        "similarity_percent": {"novice": round(novice, 2), "experienced": round(experienced, 2)},
        "sequence_length": len(merged),
    }


def self_test() -> int:
    """Check merging, the decision, bad input and the paths-file round trip without STA."""
    data = {"code": "Code_A", "paths": {"novice": "ABCD", "experienced": "AEHI"}}
    assert merge_repeats("AAEEEHHIA") == "AEHIA"
    result = predict("aaehhi", data)
    assert result["prediction"] == "experienced" and result["sequence_length"] == 4
    assert result["similarity_percent"] == {"novice": 25.0, "experienced": 100.0}
    for bad_sequence in ("", "ABZ"):
        try:
            predict(bad_sequence, data)
        except ValueError:
            continue
        raise AssertionError(f"{bad_sequence!r} should be refused")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "paths.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        assert predict("ABCD", json.loads(path.read_text(encoding="utf-8")))["prediction"] == "novice"
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sequence", nargs="?", help="AOI sequence of one new Developer")
    parser.add_argument("--tsv", type=Path, help="STA-DS input file with the new Developer(s)")
    parser.add_argument("--save", type=Path, metavar="FOLDER", help="build the paths from the converter files")
    parser.add_argument("--sta", type=Path, help="path to sta-ds-custom-participantbased.py (with --save)")
    parser.add_argument("--code", default="Code_A", help="file name prefix of the code (with --save)")
    parser.add_argument("--paths", type=Path, default=PATHS_FILE, help="paths file to write or read")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.save:
        if args.sta is None:
            parser.error("--save needs --sta")
        print(json.dumps(save_paths(args.save, args.sta, args.code, args.paths), indent=2))
        return 0
    if args.sequence is None and args.tsv is None:
        parser.error("give a sequence, --tsv or --save")
    data = json.loads(args.paths.read_text(encoding="utf-8"))
    if args.tsv:
        developers = read_developers(args.tsv)[1]
        results = []
        for developer, rows in developers.items():
            results.append({"developer": developer, **predict(sequence_of(rows), data)})
        print(json.dumps(results, indent=2))
    else:
        print(json.dumps(predict(args.sequence, data), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
