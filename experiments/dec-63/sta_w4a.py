"""DEC-63: Scanpath Trend Analysis, ported to Python 3 from the code of the W4A 2020 study.

  sta_w4a.py --test                             self-check (stdlib only)

Source: Eraslan, Yesilada, Yaneva and Harper, Autism_Detection_With_STA.py, CC BY 4.0,
https://doi.org/10.5281/zenodo.3668740 (md5 b413ccad6510acfdf5fc65f0137977b2).

Changes to the original: Python 3, readable names, input taken from memory instead of files, and
the threshold passed as a number of readers. The steps and tie rules are the original ones, including
one quirk: a visit made by exactly one reader is never removed in the first pass.
"""

import argparse
import itertools

# (AOI letter, duration in ms) per fixation, in time order
Fixations = list[tuple[str, int]]
# (AOI letter, rank of the visit). Rank 1 is the reader's longest visit to that AOI
Visit = tuple[str, int]
# (visit, duration in ms) per fixation, in time order
Numbered = list[tuple[Visit, int]]


def collapse(letters) -> str:
    """Join AOI letters, keeping one of each run of equal neighbours ("AAB" -> "AB")."""
    return "".join(letter for letter, _ in itertools.groupby(letters))


def number_fixations(fixations: Fixations) -> Numbered:
    """Name every fixation by its AOI and the duration rank of the visit it belongs to."""
    visits_so_far = {}
    by_order = []
    previous = None
    for aoi, duration in fixations:
        if aoi != previous:
            visits_so_far[aoi] = visits_so_far.get(aoi, 0) + 1
        by_order.append(((aoi, visits_so_far[aoi]), duration))
        previous = aoi

    totals = {}
    for visit, duration in by_order:
        totals[visit] = totals.get(visit, 0) + duration

    ranks = {}
    for aoi in visits_so_far:
        same_aoi = [visit for visit in totals if visit[0] == aoi]
        # sort, then reverse: among equal durations the later visit ranks first, as in the original
        ordered = sorted(same_aoi, key=totals.get)
        for rank, visit in enumerate(reversed(ordered), start=1):
            ranks[visit] = (aoi, rank)
    return [(ranks[visit], duration) for visit, duration in by_order]


def important_visits(readers: list[Numbered], needed: float) -> set[Visit]:
    """First pass: visits at least as frequent and as long as the weakest widely shared visit."""
    counts, durations, reader_counts = {}, {}, {}
    for reader in readers:
        for visit, duration in reader:
            counts[visit] = counts.get(visit, 0) + 1
            durations[visit] = durations.get(visit, 0) + duration
        for visit in {visit for visit, _ in reader}:
            reader_counts[visit] = reader_counts.get(visit, 0) + 1

    shared = [visit for visit, count in reader_counts.items() if count >= needed]
    if not shared:
        return set()
    least_count = min(counts[visit] for visit in shared)
    least_duration = min(durations[visit] for visit in shared)

    important = set()
    for visit, count in counts.items():
        # the original keeps the reader count in its "important" flag, and 1 == True in Python
        passes = count >= least_count and durations[visit] >= least_duration
        if passes or reader_counts[visit] == 1:
            important.add(visit)
    return important


def position_values(reader: Numbered) -> list[tuple[Visit, int, int, float]]:
    """Merge a reader's neighbouring fixations of one visit and value each by its position.

    Returns:
        (visit, number of fixations, total duration, position value from 1.0 down to 0.1).
    """
    runs = []
    for visit, group in itertools.groupby(reader, key=lambda fixation: fixation[0]):
        durations = [duration for _, duration in group]
        runs.append((visit, len(durations), sum(durations)))
    step = 0.9 / (len(runs) - 1) if len(runs) > 1 else 0
    return [(*run, 1 - position * step) for position, run in enumerate(runs)]


def trending_path(readers: list[Numbered], needed: float) -> str:
    """Trending path of a group.

    Args:
        readers: numbered fixations of the training Developers.
        needed: readers that must share a visit (tolerance level times group size).
    """
    important = important_visits(readers, needed)
    if not important:
        return ""
    # visit -> [fixations, duration, position value, runs]
    totals = {}
    for reader in readers:
        kept = [fixation for fixation in reader if fixation[0] in important]
        for visit, count, duration, value in position_values(kept):
            total = totals.setdefault(visit, [0, 0, 0, 0])
            total[0] += count
            total[1] += duration
            total[2] += value
            total[3] += 1

    least_value = min(total[2] for total in totals.values() if total[3] >= needed)
    chosen = [visit for visit in totals if totals[visit][2] >= least_value]
    chosen.sort(key=lambda visit: (totals[visit][2], totals[visit][1], totals[visit][0]))
    return collapse(aoi for aoi, _ in reversed(chosen))


def similarity(first: str, second: str) -> float:
    """String-edit similarity of two AOI sequences in percent."""
    previous = list(range(len(second) + 1))
    for row, first_aoi in enumerate(first, start=1):
        current = [row]
        for column, second_aoi in enumerate(second, start=1):
            substitution = previous[column - 1] + (first_aoi != second_aoi)
            current.append(min(substitution, previous[column] + 1, current[column - 1] + 1))
        previous = current
    longest = max(len(first), len(second))
    return 100.0 * (1 - previous[-1] / longest) if longest else 100.0


def self_test() -> None:
    """Check the ranks, one path worked out by hand and the similarity (SYNTHETIC)."""
    numbered = number_fixations([("A", 100), ("A", 100), ("B", 50), ("A", 300), ("B", 50)])
    # the second visit to A is the longest; the two equal visits to B rank the later one first
    assert [visit for visit, _ in numbered] == [("A", 2), ("A", 2), ("B", 2), ("A", 1), ("B", 1)]
    readers = [
        number_fixations([("A", 100), ("B", 100), ("C", 100)]),
        number_fixations([("A", 100), ("C", 100)]),
    ]
    # B was made by one reader only, so it passes although two readers are needed
    assert trending_path(readers, 2.0) == "ABC"
    assert trending_path([number_fixations([("A", 1)]), number_fixations([("B", 1)])], 2.0) == ""
    assert similarity("AEHI", "AEHEI") == 80.0
    print("self-test ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true", required=True)
    parser.parse_args()
    self_test()
