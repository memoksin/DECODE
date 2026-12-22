"""DEC-109: is the accuracy different from chance and from the baselines?

  significance.py <folder with pred_*.csv>     p-value tables for both variants
  significance.py --test                       self-check (stdlib only)

Input: the per-Developer prediction files written by DEC-102 and DEC-108
(columns: code, method, developer, group, predicted), for example
  pred_sta_drop.csv, pred_baseline_drop.csv, pred_sta_snap100.csv, pred_baseline_snap100.csv

Two tests, both exact, both computed from the 36 predictions only:
  1. Against chance: exact binomial test, null hypothesis "each Developer is right with
     probability 0.5". An "undecided" prediction counts as wrong, as in DEC-102.
  2. STA against each baseline: exact McNemar test on the same 36 Developers. Only the
     Developers where exactly one of the two methods is right carry information.

Not done here: the permutation test (shuffle labels, rerun the whole leave-one-out). It needs the
DEC-102 runner, not just the predictions; see docs/dec-109-significance.md.
"""

import argparse
import csv
import math
import platform
import sys
from pathlib import Path

VARIANTS = ("drop", "snap100")
STA_METHOD = "sta"
CHANCE_RATE = 0.5

# Developer -> was the prediction right
Correctness = dict[str, bool]


def read_correctness(path: Path) -> dict[str, Correctness]:
    """Read one prediction CSV and return, per method, which Developers were classified right."""
    by_method: dict[str, Correctness] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            method_results = by_method.setdefault(row["method"], {})
            method_results[row["developer"]] = row["predicted"] == row["group"]
    return by_method


def binomial_tail(trials: int, successes: int) -> float:
    """P(X <= successes) for X ~ Binomial(trials, 0.5), exact."""
    return sum(math.comb(trials, k) for k in range(successes + 1)) / 2**trials


def binomial_two_sided(trials: int, successes: int) -> float:
    """Exact two-sided p-value of the binomial test with success probability 0.5.

    The distribution is symmetric, so the two-sided value is twice the smaller tail.
    """
    smaller_tail = binomial_tail(trials, min(successes, trials - successes))
    return min(1.0, 2 * smaller_tail)


def binomial_greater(trials: int, successes: int) -> float:
    """Exact one-sided p-value: P(X >= successes) under chance (probability 0.5)."""
    return binomial_tail(trials, trials - successes)


def mcnemar_exact(first: Correctness, second: Correctness) -> tuple[int, int, float]:
    """Exact McNemar test for two methods on the same Developers.

    Returns (first_only, second_only, p): the number of Developers only the first / only the
    second method got right, and the two-sided p-value. Under "no difference" the discordant
    Developers split 50/50, so this is a binomial test on them.
    """
    if first.keys() != second.keys():
        raise ValueError("the two methods must cover the same Developers")
    first_only = sum(1 for developer in first if first[developer] and not second[developer])
    second_only = sum(1 for developer in first if second[developer] and not first[developer])
    discordant = first_only + second_only
    if discordant == 0:
        return first_only, second_only, 1.0
    return first_only, second_only, binomial_two_sided(discordant, first_only)


def chance_rows(variant: str, methods: dict[str, Correctness]) -> list[str]:
    """Markdown table rows: accuracy and p against chance for every method of one variant."""
    rows = []
    for method, results in methods.items():
        trials = len(results)
        right = sum(results.values())
        rows.append(
            f"| {variant} | {method} | {right}/{trials} ({100 * right / trials:.1f}%) "
            f"| {binomial_two_sided(trials, right):.3f} | {binomial_greater(trials, right):.3f} |"
        )
    return rows


def mcnemar_rows(variant: str, methods: dict[str, Correctness]) -> list[str]:
    """Markdown table rows: STA against every other method of one variant (McNemar)."""
    sta = methods[STA_METHOD]
    rows = []
    for method, results in methods.items():
        if method == STA_METHOD:
            continue
        sta_only, other_only, p_value = mcnemar_exact(sta, results)
        rows.append(f"| {variant} | sta vs {method} | {sta_only} | {other_only} | {p_value:.3f} |")
    return rows


def load_variant(folder: Path, variant: str) -> dict[str, Correctness]:
    """Load STA and baseline predictions of one variant into one method -> correctness map."""
    methods: dict[str, Correctness] = {}
    for kind in ("sta", "baseline"):
        methods.update(read_correctness(folder / f"pred_{kind}_{variant}.csv"))
    return methods


def run(folder: Path) -> None:
    """Print the environment and both p-value tables for every variant."""
    all_methods = {variant: load_variant(folder, variant) for variant in VARIANTS}
    print(f"Python {platform.python_version()}, standard library only (math, csv)")
    print()
    print("Against chance (null: right with probability 0.5)")
    print("| variant | method | correct | p two-sided | p one-sided (better than chance) |")
    print("|---|---|---|---|---|")
    for variant, methods in all_methods.items():
        print("\n".join(chance_rows(variant, methods)))
    print()
    print("STA against baseline (exact McNemar, same Developers)")
    print("| variant | pair | only STA right | only baseline right | p two-sided |")
    print("|---|---|---|---|---|")
    for variant, methods in all_methods.items():
        print("\n".join(mcnemar_rows(variant, methods)))


def self_test() -> int:
    """Check the tests against values computed with scipy.stats.binomtest (scipy 1.17.1)."""
    assert math.isclose(binomial_two_sided(36, 21), 0.4050322461407632)
    assert math.isclose(binomial_two_sided(36, 23), 0.13249816396273675)
    assert binomial_two_sided(10, 5) == 1.0
    assert math.isclose(binomial_greater(10, 10), 1 / 1024)
    assert binomial_greater(10, 0) == 1.0

    first = {"a": True, "b": True, "c": True, "d": True, "e": True, "f": False}
    second = {"a": False, "b": False, "c": False, "d": False, "e": False, "f": False}
    only_first, only_second, p_value = mcnemar_exact(first, second)
    assert (only_first, only_second) == (5, 0)
    assert math.isclose(p_value, 0.0625)
    assert mcnemar_exact(first, first) == (0, 0, 1.0)
    print("self-check ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?", type=Path, help="folder with the pred_*.csv files")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.folder is None:
        parser.error("a folder is required (or --test)")
    run(args.folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
