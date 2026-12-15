"""DEC-68: tell which trending path a Developer's AOI sequence is closer to.

  compare.py ABCABD --novice ABDEFGAHEGI --experienced AEHEDI    one sequence
  compare.py --table synthetic_cases.csv --novice ... --experienced ...
                                                  CSV with developer, group, sequence
  compare.py --test                               self-check (stdlib only)

Similarity is 100 * (1 - edit_distance / length of the longer sequence).
The edit distance is Levenshtein's: the fewest insertions, deletions and substitutions
that turn one sequence into the other.
"""

import argparse
import csv
import sys
from pathlib import Path

UNDECIDED = "undecided"


def edit_distance(first: str, second: str) -> int:
    """Levenshtein distance between two AOI sequences."""
    # previous[j] = distance between the part of `first` read so far and second[:j]
    previous = list(range(len(second) + 1))
    for i, first_aoi in enumerate(first, start=1):
        current = [i]
        for j, second_aoi in enumerate(second, start=1):
            substitution = previous[j - 1] + (first_aoi != second_aoi)
            deletion = previous[j] + 1
            insertion = current[j - 1] + 1
            current.append(min(substitution, deletion, insertion))
        previous = current
    return previous[-1]


def similarity(first: str, second: str) -> float:
    """Similarity of two AOI sequences in percent (100 = identical)."""
    longest = max(len(first), len(second))
    if longest == 0:
        return 100.0
    return 100.0 * (1 - edit_distance(first, second) / longest)


def classify(sequence: str, novice_path: str, experienced_path: str) -> tuple[str, float, float]:
    """Compare one sequence with both trending paths.

    Returns:
        (label, novice similarity, experienced similarity). The label is "undecided" on a tie,
        because picking a side there would be a coin toss shown as a result.
    """
    novice = similarity(sequence, novice_path)
    experienced = similarity(sequence, experienced_path)
    if experienced > novice:
        return "experienced", novice, experienced
    if novice > experienced:
        return "novice", novice, experienced
    return UNDECIDED, novice, experienced


def run_table(table_path: Path, novice_path: str, experienced_path: str) -> dict[str, int]:
    """Classify every row of a CSV (developer, group, sequence), print a Markdown table.

    Returns:
        Counts of correct, wrong and undecided rows.
    """
    counts = {"correct": 0, "wrong": 0, UNDECIDED: 0}
    print("| Developer | Gerçek grup | Dizi | Novice % | Experienced % | Sonuç |")
    print("|---|---|---|---|---|---|")
    with table_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            label, novice, experienced = classify(row["sequence"], novice_path, experienced_path)
            if label == UNDECIDED:
                counts[UNDECIDED] += 1
            elif label == row["group"]:
                counts["correct"] += 1
            else:
                counts["wrong"] += 1
            print(
                f"| {row['developer']} | {row['group']} | {row['sequence']} "
                f"| {novice:.2f} | {experienced:.2f} | {label} |"
            )
    print(f"\ncorrect {counts['correct']}, wrong {counts['wrong']}, undecided {counts[UNDECIDED]}")
    return counts


def self_test() -> int:
    """Check the distance, the similarity and the decision rule."""
    assert edit_distance("", "ABC") == 3
    assert edit_distance("ABC", "ABC") == 0
    assert edit_distance("ABC", "AXC") == 1
    assert edit_distance("AEHI", "AEHEI") == 1
    assert edit_distance("ABCD", "BCDA") == 2
    assert similarity("", "") == 100.0
    assert similarity("AEHI", "AEHEI") == 80.0
    # STA-DS printed min 54.55 and max 72.73 for this path on the DEC-63 synthetic novices
    novices = ["ABCDEFGHI", "ABCADEFGHI", "ABDEFEGHI", "ABCDEFGHGI"]
    scores = [similarity(sequence, "ABDEFGAHEGI") for sequence in novices]
    assert round(min(scores), 2) == 54.55 and round(max(scores), 2) == 72.73, scores
    assert classify("AEHI", "ABCD", "AEHI")[0] == "experienced"
    assert classify("ABCD", "ABCD", "AEHI")[0] == "novice"
    assert classify("A", "AB", "AC")[0] == UNDECIDED
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sequence", nargs="?", help="AOI sequence, e.g. ABCABD")
    parser.add_argument("--table", type=Path, help="CSV with developer, group, sequence")
    parser.add_argument("--novice", help="novice trending path")
    parser.add_argument("--experienced", help="experienced trending path")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.novice or not args.experienced:
        parser.error("--novice and --experienced are required")
    if args.table:
        run_table(args.table, args.novice, args.experienced)
    elif args.sequence:
        label, novice, experienced = classify(args.sequence, args.novice, args.experienced)
        print(f"{label} (novice {novice:.2f}%, experienced {experienced:.2f}%)")
    else:
        parser.error("give a sequence or --table")
    return 0


if __name__ == "__main__":
    sys.exit(main())
