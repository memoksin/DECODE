"""DEC-109: is the DEC-108 accuracy better than chance, and does STA differ from the baselines?

  significance.py <fixations.csv> [--permutations 2000]
  significance.py --test                         self-check (stdlib only)

Three tests; "undecided" always counts as incorrect:
  binomial     exact, one-sided: this many correct answers or more when guessing with probability 0.5,
               and when always naming the larger group.
  permutation  the group labels are shuffled (group sizes stay the same) and the whole leave-one-out run is
               repeated. p = (shuffles at least as good + 1) / (shuffles + 1). It needs no assumption about
               the chance level, so it is the main test.
  McNemar      exact, two-sided, on the readers that only one of the two methods got right.
"""

import argparse
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-108"))

import baseline
import convert

SEED = 109


def binomial_p(correct: int, readers: int, chance: float) -> float:
    """Probability of at least this many correct answers by guessing."""
    return sum(comb(readers, k) * chance**k * (1 - chance) ** (readers - k) for k in range(correct, readers + 1))


def mcnemar_p(only_first: int, only_second: int) -> float:
    """Exact two-sided McNemar test on the readers where exactly one method is correct."""
    total = only_first + only_second
    if total == 0:
        return 1.0
    return min(1.0, 2 * binomial_p(max(only_first, only_second), total, 0.5))


def correct_readers(groups: baseline.Groups, predictions: dict[str, str]) -> set[str]:
    """Readers whose predicted group is the real one."""
    return {name for group, members in groups.items() for name in members if predictions[name] == group}


def shuffled(groups: baseline.Groups, seed: int) -> baseline.Groups:
    """The same readers with randomly dealt group labels; both group sizes stay the same."""
    readers = {name: visits for members in groups.values() for name, visits in members.items()}
    labels = [group for group, members in groups.items() for _ in members]
    random.Random(seed).shuffle(labels)
    result = {group: {} for group in groups}
    for (name, visits), label in zip(readers.items(), labels, strict=True):
        result[label][name] = visits
    return result


def shuffled_totals(groups: baseline.Groups, seed: int) -> dict[str, int]:
    """Correct answers of every method on one shuffle."""
    dealt = shuffled(groups, seed)
    return {name: baseline.score(dealt, predict(dealt))["total"] for name, predict in baseline.METHODS.items()}


def permutation_p(observed: int, totals: list[int]) -> float:
    """Share of shuffles at least as good as the real labels, counting the real labels as one shuffle."""
    return (sum(total >= observed for total in totals) + 1) / (len(totals) + 1)


def report(variant: str, groups: baseline.Groups, permutations: int, pool: ProcessPoolExecutor) -> None:
    """Print all tests of one variant."""
    correct = {name: correct_readers(groups, predict(groups)) for name, predict in baseline.METHODS.items()}
    readers = sum(map(len, groups.values()))
    larger_share = max(map(len, groups.values())) / readers
    seeds = range(SEED * 1_000_000, SEED * 1_000_000 + permutations)
    runs = list(pool.map(partial(shuffled_totals, groups), seeds, chunksize=10))
    for name, found in correct.items():
        totals = [run[name] for run in runs]
        cells = [variant, name, f"{len(found)}/{readers}", f"{sum(totals) / len(totals):.1f}"]
        p_values = [
            permutation_p(len(found), totals),
            binomial_p(len(found), readers, 0.5),
            binomial_p(len(found), readers, larger_share),
        ]
        print("| " + " | ".join(cells + [f"{p:.3f}" for p in p_values]) + " |")
    for name in ("dwell", "forward"):
        only_sta, only_other = len(correct["STA"] - correct[name]), len(correct[name] - correct["STA"])
        p = mcnemar_p(only_sta, only_other)
        print(f"McNemar STA vs {name}: only STA {only_sta}, only {name} {only_other}, p = {p:.3f}", flush=True)


def run(fixations_path: Path, permutations: int) -> None:
    """Test both variants of DEC-104 on all available processor cores."""
    fixations = convert.read_fixations(fixations_path)
    print("| Variant | Method | Correct | Mean of shuffles | p permutation | p vs 50% | p vs larger group |")
    print("|---|---|---|---|---|---|---|")
    with ProcessPoolExecutor() as pool:
        for variant, snap_top in baseline.VARIANTS.items():
            report(variant, baseline.load_groups(fixations, snap_top, set()), permutations, pool)


def self_test() -> None:
    """Check the three p-values against known numbers and the shuffle (SYNTHETIC)."""
    assert round(binomial_p(23, 36, 0.5), 3) == 0.066  # published in docs/dec-102-leave-one-out.md
    assert round(binomial_p(21, 36, 19 / 36), 3) == 0.309
    assert mcnemar_p(0, 0) == 1.0 and mcnemar_p(3, 3) == 1.0
    assert mcnemar_p(6, 0) == 0.03125  # 2 * 0.5**6
    assert permutation_p(5, [1, 5, 6]) == 0.75
    groups = {
        "experienced": {f"E{index}": [(100, 0), (100, 1)] for index in range(5)},
        "novice": {f"N{index}": [(100, 8), (100, 7)] for index in range(4)},
    }
    dealt = shuffled(groups, 1)
    assert [len(members) for members in dealt.values()] == [5, 4]
    assert {name for members in dealt.values() for name in members} == {*groups["experienced"], *groups["novice"]}
    assert shuffled(groups, 1) == dealt != groups
    for predict in baseline.METHODS.values():
        assert len(correct_readers(groups, predict(groups))) == 9
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fixations", nargs="?", type=Path, help="CSV from DEC-104 batch_fixations.py")
    parser.add_argument("--permutations", type=int, default=2000)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    elif args.fixations is None:
        parser.error("give a fixations file (or --test)")
    else:
        run(args.fixations, args.permutations)


if __name__ == "__main__":
    main()
