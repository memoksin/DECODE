"""DEC-109: permutation test of the DEC-102 and DEC-108 classifiers.

  permutation.py <fixations.csv> [--permutations 2000] [--code B]
  permutation.py --test                          self-check (stdlib only)

The group labels are shuffled (group sizes stay the same) and the whole leave-one-out run is repeated.
p = (shuffles at least as good as the real labels + 1) / (shuffles + 1). Unlike the binomial test in
significance.py, this does not assume that the leave-one-out predictions are independent.
The baselines are the ones of DEC-108. STA uses fast_sta.py, which gives the same paths as STA-DS.
"""

import argparse
import random
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / folder) for folder in ("dec-68", "dec-102", "dec-104", "dec-108")]

import baseline
import convert
import fast_sta
import leave_one_out as loo
from compare import classify

# code letter -> name in the fixations file, snippet name and image size in pixels (DEC-87)
CODES = {"A": ("Code A", "LengthOfLast", (747, 435)), "B": ("Code B", "InsertSort", (615, 385))}
CODE_NAME, _, IMAGE_SIZE = CODES["A"]
# DEC-104: gaze above the image is dropped, or counted in the top row up to 100 px
VARIANTS = {"drop": 0, "snap100": 100}
SEED = 109

# group name -> Developer -> converter rows, as in DEC-102
Groups = dict[str, dict[str, list[str]]]
# Returns one dict per Developer: developer, group, predicted
Method = Callable[[Groups], list[dict]]


def select_code(letter: str) -> str:
    """Switch the code that is analysed and return its snippet name."""
    # only the parent process reads these two, the workers receive ready-made groups
    global CODE_NAME, IMAGE_SIZE
    CODE_NAME, snippet, IMAGE_SIZE = CODES[letter]
    return snippet


def load_groups(fixations: list[dict], snap_top: int) -> Groups:
    """Merged converter rows (DEC-104) per group and Developer."""
    records, _ = convert.convert(fixations, {CODE_NAME: IMAGE_SIZE}, merge=True, snap_top=snap_top)
    groups = {group: {} for group in loo.GROUPS}
    for (_, group), visits in records.items():
        for row in convert.sta_lines(visits)[1:]:
            groups[group].setdefault(row.split("\t")[loo.DEVELOPER_COLUMN], []).append(row)
    return groups


def visits_of(rows: list[str]) -> fast_sta.Visits:
    """(duration, AOI index) of every converter row."""
    cells = [row.split("\t") for row in rows]
    return [(int(row[baseline.DURATION_COLUMN]), int(row[baseline.AOI_COLUMN])) for row in cells]


def sta_results(groups: Groups) -> list[dict]:
    """DEC-102's leave-one-out STA classification with the faster path builder."""
    numbered, sequences = {}, {}
    for members in groups.values():
        for name, rows in members.items():
            visits = visits_of(rows)
            numbered[name] = fast_sta.number_visits(visits)
            sequences[name] = fast_sta.sequence_of(visits)

    @cache
    def path_without(group: str, left_out: str | None) -> str:
        """Trending path of a group; None keeps every reader."""
        names = [name for name in groups[group] if name != left_out]
        return fast_sta.best_path([numbered[name] for name in names], [sequences[name] for name in names])

    results = []
    for group, members in groups.items():
        for name in members:
            paths = {other: path_without(other, name if other == group else None) for other in groups}
            predicted = classify(sequences[name], paths["novice"], paths["experienced"])[0]
            results.append({"developer": name, "group": group, "predicted": predicted})
    return results


def baseline_results(name: str, groups: Groups) -> list[dict]:
    """One DEC-108 baseline, unchanged."""
    feature, classifier = baseline.methods()[name]
    return baseline.leave_one_out(baseline.extract_features(groups, feature), classifier)


METHODS: dict[str, Method] = {
    "sta": sta_results,
    "dwell_share": partial(baseline_results, "dwell_share"),
    "forward_share": partial(baseline_results, "forward_share"),
}


def count_correct(results: list[dict]) -> int:
    """Number of right answers; undecided counts as wrong."""
    return sum(result["predicted"] == result["group"] for result in results)


def shuffled(groups: Groups, seed: int) -> Groups:
    """The same readers with randomly dealt group labels; both group sizes stay the same."""
    readers = {name: rows for members in groups.values() for name, rows in members.items()}
    labels = [group for group, members in groups.items() for _ in members]
    random.Random(seed).shuffle(labels)
    result = {group: {} for group in groups}
    for (name, rows), label in zip(readers.items(), labels, strict=True):
        result[label][name] = rows
    return result


def shuffled_totals(groups: Groups, seed: int) -> dict[str, int]:
    """Correct answers of every method on one shuffle."""
    dealt = shuffled(groups, seed)
    return {name: count_correct(method(dealt)) for name, method in METHODS.items()}


def permutation_p(observed: int, totals: list[int]) -> float:
    """Share of shuffles at least as good as the real labels, counting the real labels as one shuffle."""
    return (sum(total >= observed for total in totals) + 1) / (len(totals) + 1)


def run(fixations_path: Path, permutations: int) -> None:
    """Test every method on both variants, on all available processor cores."""
    fixations = convert.read_fixations(fixations_path)
    seeds = range(SEED * 1_000_000, SEED * 1_000_000 + permutations)
    print("| Variant | Method | Experienced | Novice | Total | Undecided | Mean of shuffles | p |")
    print("|---|---|---|---|---|---|---|---|")
    with ProcessPoolExecutor() as pool:
        for variant, snap_top in VARIANTS.items():
            groups = load_groups(fixations, snap_top)
            runs = list(pool.map(partial(shuffled_totals, groups), seeds, chunksize=10))
            for name, method in METHODS.items():
                results = method(groups)
                totals = [shuffle[name] for shuffle in runs]
                p = permutation_p(count_correct(results), totals)
                row = loo.accuracy_row(name, results)
                print(f"| {variant} {row} {sum(totals) / len(totals):.1f} | {p:.3f} |", flush=True)


def self_test() -> None:
    """Check the shuffle, the p-value and every method on separable data (SYNTHETIC)."""
    assert permutation_p(5, [1, 5, 6]) == 0.75
    fixations = []
    for group, places in (("experienced", ((10, 10), (300, 10))), ("novice", ((10, 400), (300, 400)))):
        for index in range(4):
            for x, y in places:
                fixations.append(
                    {
                        "developer": f"{group[0]}{index}",
                        "code": CODE_NAME,
                        "group": group,
                        "x": str(x),
                        "y": str(y),
                        "duration_ms": "100",
                    }
                )
    groups = load_groups(fixations, 0)
    assert visits_of(groups["novice"]["n0"]) == [(100, 6), (100, 7)]
    assert count_correct(sta_results(groups)) == 8
    assert count_correct(METHODS["dwell_share"](groups)) == 8
    dealt = shuffled(groups, 1)
    assert [len(members) for members in dealt.values()] == [4, 4]
    assert {*dealt["experienced"], *dealt["novice"]} == {*groups["experienced"], *groups["novice"]}
    assert shuffled(groups, 1) == dealt
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fixations", nargs="?", type=Path, help="CSV from DEC-104 batch_fixations.py")
    parser.add_argument("--permutations", type=int, default=2000)
    parser.add_argument("--code", choices=CODES, default="A", help="code letter (DEC-87)")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    elif args.fixations is None:
        parser.error("give a fixations file (or --test)")
    else:
        select_code(args.code)
        run(args.fixations, args.permutations)


if __name__ == "__main__":
    main()
