"""DEC-102: Scanpath Trend Analysis with tolerance level, ported from Eraslan's STA_withToleranceLevel.py.

  sta_tolerance.py --test                       self-check (stdlib only)

Source: Eraslan, S. STA, https://github.com/SukruEraslan/sta, commit 8c3939e, STA_withToleranceLevel.py.

Kept from the original: the two passes, the tie rules, the highestFidelity=True choice of the tolerance
level, and one quirk: a visit made by exactly one reader is never removed in the first pass.
Changes: Python 3, readable names, AOI sequences taken from memory (the raw-gaze stage is left out),
the threshold passed as a number of readers, and path and similarity supplied by the caller so that
they can be cached.
"""

import argparse
import itertools
from collections.abc import Callable
from statistics import median

# (AOI letter, duration in ms) per fixation, in time order
Fixations = list[tuple[str, int]]
# (AOI letter, rank of the visit). Rank 1 is the reader's longest visit to that AOI
Visit = tuple[str, int]
# (visit, duration in ms) per fixation, in time order
Numbered = list[tuple[Visit, int]]

# The tolerance levels highestFidelity tries, in percent
LEVELS = range(101)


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
    """Second pass: the trending path of a group.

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


def highest_fidelity(
    path_at: Callable[[int], str], similarity_to: Callable[[str, str], float], names: list[str]
) -> tuple[str, int]:
    """Choose the tolerance level as highestFidelity=True does in the original.

    Args:
        path_at: tolerance level in percent -> trending path at that level.
        similarity_to: (path, reader name) -> similarity in percent.
        names: the readers the path was built from.

    Returns:
        The path with the highest median similarity to the readers, and its level in percent.
        Among equal medians the higher level wins.
    """
    best_path, best_percent, best_median = "", 0, -1.0
    for percent in LEVELS:
        path = path_at(percent)
        middle = median(similarity_to(path, name) for name in names)
        if middle >= best_median:
            best_path, best_percent, best_median = path, percent, middle
    return best_path, best_percent


def self_test() -> None:
    """Run the standalone checks for sta_tolerance."""
    import runpy
    from pathlib import Path

    checks = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tests" / "test_sta_tolerance.py"))
    return checks["self_test"]()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true", required=True)
    parser.parse_args()
    self_test()
