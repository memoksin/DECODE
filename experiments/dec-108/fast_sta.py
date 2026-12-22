"""DEC-108: the STA trending path of DEC-63, rewritten so thousands of leave-one-out runs are possible.

  fast_sta.py <fixations.csv> --sta <sta-ds-custom-participantbased.py>   compare with STA-DS on real data
  fast_sta.py --test                                                      self-check (stdlib only)

Same steps and tie rules as STA-DS (Eraslan, commit 8c3939e), about 100 times faster: work that depends on
one reader is done once, and tolerance levels that keep the same AOIs are tried once. Input must already
have repeated AOIs merged (convert.py --merge). STA-DS stays the reference: rerun the comparison above
after any change here.
"""

import argparse
import sys
from functools import cache
from math import ceil
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / folder) for folder in ("dec-68", "dec-102", "dec-104")]

LETTERS = "ABCDEFGHI"
TOLERANCE_PERCENTS = range(50, 100)

# (duration in ms, AOI index) per merged visit, in time order
Visits = list[tuple[int, int]]
# (AOI index, rank of the visit) -> visit duration, in time order. Rank 1 is the reader's longest visit to the AOI
Numbered = dict[tuple[int, int], int]


@cache
def edit_distance(first: str, second: str) -> int:
    """Levenshtein distance with bit operations (Myers, 1999; Hyyrö, 2003): one step per letter of `second`."""
    if not first:
        return len(second)
    positions = {}
    for index, letter in enumerate(first):
        positions[letter] = positions.get(letter, 0) | 1 << index
    everything, last = (1 << len(first)) - 1, 1 << (len(first) - 1)
    # bit i tells whether the distance grows (or shrinks) by one between row i and row i + 1
    grows, shrinks, distance = everything, 0, len(first)
    for letter in second:
        match = positions.get(letter, 0)
        diagonal = (((match & grows) + grows) ^ grows) | match | shrinks
        up = shrinks | ~(diagonal | grows) & everything
        down = grows & diagonal
        distance += bool(up & last) - bool(down & last)
        up = up << 1 | 1
        grows = (down << 1 | ~(diagonal | up)) & everything
        shrinks = up & diagonal & everything
    return distance


def similarity(first: str, second: str) -> float:
    """DEC-68 similarity in percent."""
    longest = max(len(first), len(second))
    return 100.0 * (1 - edit_distance(first, second) / longest) if longest else 100.0


def sequence_of(visits: Visits) -> str:
    """AOI letters of the visits."""
    return "".join(LETTERS[aoi] for _, aoi in visits)


def number_visits(visits: Visits) -> Numbered:
    """Name each visit by its AOI and its rank by duration; on equal durations the later visit comes first."""
    ranks = {}
    for aoi in {aoi for _, aoi in visits}:
        indexes = [index for index, (_, other) in enumerate(visits) if other == aoi]
        indexes.sort(key=lambda index: visits[index][0])
        for rank, index in enumerate(reversed(indexes), start=1):
            ranks[index] = (aoi, rank)
    return {ranks[index]: duration for index, (duration, _) in enumerate(visits)}


def important_visits(readers: list[Numbered], needed: int) -> set[tuple[int, int]]:
    """First pass of STA: visits at least as frequent and as long as the weakest widely shared visit."""
    counts, durations = {}, {}
    for reader in readers:
        for visit, duration in reader.items():
            counts[visit] = counts.get(visit, 0) + 1
            durations[visit] = durations.get(visit, 0) + duration
    shared = [visit for visit, count in counts.items() if count >= needed]
    if not shared:
        return set()
    least_count = min(counts[visit] for visit in shared)
    least_duration = min(durations[visit] for visit in shared)
    # STA-DS reuses its reader-count field as the "important" flag and tests it with `== True`, so a visit
    # made by exactly one reader always passes. Kept, because the results must match the published tool.
    return {
        visit
        for visit in counts
        if counts[visit] == 1 or (counts[visit] >= least_count and durations[visit] >= least_duration)
    }


def trending_path(readers: list[Numbered], needed: int) -> str:
    """Second pass of STA: order the important visits by their summed position value.

    Args:
        readers: numbered visits of the training Developers.
        needed: number of readers that must share a visit (tolerance level times group size).
    """
    important = important_visits(readers, needed)
    # visit -> [readers, total duration, total position value]
    totals = {}
    for reader in readers:
        kept = [visit for visit in reader if visit in important]
        step = 0.9 / (len(kept) - 1) if len(kept) > 1 else 0
        for position, visit in enumerate(kept):
            total = totals.setdefault(visit, [0, 0, 0])
            total[0] += 1
            total[1] += reader[visit]
            total[2] += 1 - position * step
    shared_values = [value for count, _, value in totals.values() if count >= needed]
    if not shared_values:
        return ""
    chosen = [visit for visit in totals if totals[visit][2] >= min(shared_values)]
    chosen.sort(key=lambda visit: (totals[visit][2], totals[visit][1], totals[visit][0]))
    path = ""
    for aoi, _ in reversed(chosen):
        if not path.endswith(LETTERS[aoi]):
            path += LETTERS[aoi]
    return path


def best_path(readers: list[Numbered], sequences: list[str]) -> str:
    """Path with the highest median similarity to the training readers; ties go to the higher tolerance."""
    best, best_median = "", -1.0
    # a visit is shared when count >= percent * readers, so only the rounded-up number matters
    for needed in sorted({ceil(percent / 100 * len(readers)) for percent in TOLERANCE_PERCENTS}):
        path = trending_path(readers, needed)
        middle = median(similarity(sequence, path) for sequence in sequences)
        if middle >= best_median:
            best, best_median = path, middle
    return best


def compare_with_reference(fixations_path: Path, sta_script: Path) -> None:
    """Build paths with STA-DS and with this file on several training sets and stop at any difference."""
    import baseline
    import convert
    import leave_one_out

    fixations = convert.read_fixations(fixations_path)
    checked = 0
    for snap_top in baseline.VARIANTS.values():
        for members in baseline.load_groups(fixations, snap_top, set()).values():
            for left_out in [None, *list(members)[::6]]:
                training = {name: visits for name, visits in members.items() if name != left_out}
                rows = {}
                for name, visits in training.items():
                    header, *rows[name] = convert.sta_lines([(name, duration, aoi) for duration, aoi in visits])
                expected = leave_one_out.sta_path_builder(sta_script, header)(rows)
                readers = [number_visits(visits) for visits in training.values()]
                found = best_path(readers, [sequence_of(visits) for visits in training.values()])
                if found != expected:
                    raise SystemExit(f"different path without {left_out}: {found} instead of {expected}")
                checked += 1
    print(f"{checked} trending paths identical to STA-DS")


def self_test() -> None:
    """Check the distance, the ranks and one path worked out by hand (SYNTHETIC)."""
    from compare import edit_distance as reference_distance

    words = ["", "A", "ABC", "AXC", "AEHI", "AEHEI", "ABCADEFGHI", "BCDA", "GHIGHIABC" * 9, "ABCHI" * 15]
    for first in words:
        for second in words:
            assert edit_distance(first, second) == reference_distance(first, second), (first, second)
    # A is visited for 100, 300 and 100 ms: the last of the two equal visits ranks before the first
    assert list(number_visits([(100, 0), (50, 1), (300, 0), (60, 1), (100, 0)])) == [
        (0, 3),
        (1, 2),
        (0, 1),
        (1, 1),
        (0, 2),
    ]
    # B passes because exactly one reader made it; its position value 0.55 is above C's 0.1 + 0.1
    readers = [number_visits([(100, 0), (100, 1), (100, 2)]), number_visits([(100, 0), (100, 2)])]
    assert trending_path(readers, 2) == "ABC"
    assert best_path(readers, ["ABC", "AC"]) == "ABC"
    # E and F were made by two of the three readers, less often than the shared A, so they are dropped
    readers = [number_visits([(100, aoi) for aoi in cells]) for cells in ((0, 4, 5), (0, 4, 5), (0,))]
    assert trending_path(readers, 3) == "A"
    assert trending_path([number_visits([(100, 0)]), number_visits([(100, 1)])], 2) == ""
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fixations", nargs="?", type=Path)
    parser.add_argument("--sta", type=Path, help="path to sta-ds-custom-participantbased.py")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    elif args.fixations is None or args.sta is None:
        parser.error("a fixations file and --sta are required (or --test)")
    else:
        compare_with_reference(args.fixations, args.sta)


if __name__ == "__main__":
    main()
