"""DEC-87: pick the Java snippets read by the most participants in both groups.

Data: Peitek et al. (2022) raw data, OSF https://osf.io/4hjbd (folder raw_data/).
Only the small files are needed: ProgrammingExperience.csv and each participant's
PsychoPy log (<id>_test_<date>.csv). Eye-tracking and EEG files are not read.

Groups: experienced = yearsOfProgramming above the median of all participants, else novice.
A trial counts when the snippet was shown and the answer was not "Skipped".
Score of a snippet = min(experienced count, novice count); ties: total count, then median
reading time (code on screen until the input screen appears).

Run:  python3 experiments/dec-87/select_code.py <raw_data folder> [output folder]
Outputs (counts and anonymous participant ids only): ranking.csv, groups.csv, code_participants.csv
Self-check: python3 experiments/dec-87/select_code.py --test
"""

import csv
import glob
import os
import statistics
import sys

# PsychoPy id -> survey id. Folder Participant46 holds the log "048_test_...", the survey
# lists 46 and no 48. (Folder Participant18 holds "019_test_...", which matches survey id 19.)
ID_FIX = {48: 46}

# Survey ids whose folder has no eye-tracking file (experiment_data.csv). Burcu Baran checked
# all 39 folders with `osf -p 4hjbd ls` on 21 Dec 2026 (DEC-104): only Participant09 lacks it.
# These people still count for the ranking (it uses PsychoPy logs), but not for trending paths.
NO_GAZE_DATA = {9}


def read_experience(path, field="yearsOfProgramming"):
    """Survey id -> value of one row of ProgrammingExperience.csv."""
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    ids = [int(x) for x in rows[0][2:]]
    for row in rows[1:]:
        if row[1] == field:
            return {i: float(v) for i, v in zip(ids, row[2:], strict=True)}
    raise ValueError(field)


def read_trials(paths):
    """Snippet -> {participant id: (reading seconds, answer)} from PsychoPy logs."""
    trials = {}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        # The last trial of an interrupted session has no participant field: take it from the file.
        pid = int(next(r["participant"] for r in rows if r.get("participant")))
        pid = ID_FIX.get(pid, pid)
        for row in rows:
            if not row.get("ImagePath"):
                continue  # instruction rows
            name = os.path.splitext(row["ImagePath"].split("\\")[-1])[0]
            seconds = float(row["image.started"]) - float(row["Image.started"])
            answer = row["ChoosenAnwer"]
            answer = "Right" if "Right" in answer else "Skipped" if "Skipped" in answer else "Wrong"
            trials.setdefault(name, {})[pid] = (seconds, answer)
    return trials


def split_groups(experience, pids):
    """Experienced = above the median of the given participants; returns (experienced, novice)."""
    median = statistics.median(experience[p] for p in pids)
    experienced = {p for p in pids if experience[p] > median}
    return experienced, set(pids) - experienced, median


def rank(trials, experienced, novice):
    """Rows sorted best first: (snippet, seen E, seen N, kept E, kept N, score, median seconds)."""
    rows = []
    for name, by_pid in trials.items():
        kept = {p for p, (_, a) in by_pid.items() if a != "Skipped"}
        seconds = [s for p, (s, a) in by_pid.items() if a != "Skipped"]
        ke, kn = len(kept & experienced), len(kept & novice)
        med = round(statistics.median(seconds), 1) if seconds else 0.0
        rows.append((name, len(set(by_pid) & experienced), len(set(by_pid) & novice), ke, kn, min(ke, kn), med))
    rows.sort(key=lambda r: (-r[5], -(r[3] + r[4]), -r[6], r[0]))
    return rows


def self_test():
    """Synthetic data: skipped trials do not count, the smaller group decides, ties use totals."""
    trials = {
        "A": {1: (10, "Right"), 2: (20, "Wrong"), 3: (30, "Right"), 4: (40, "Right")},
        "B": {1: (10, "Right"), 2: (20, "Right"), 3: (30, "Right"), 4: (40, "Skipped")},
        "C": {1: (10, "Right"), 2: (20, "Right"), 3: (30, "Right")},
    }
    experienced, novice, median = split_groups({1: 1, 2: 2, 3: 8, 4: 9}, [1, 2, 3, 4])
    assert (experienced, novice, median) == ({3, 4}, {1, 2}, 5.0)
    rows = rank(trials, experienced, novice)
    assert [r[0] for r in rows] == ["A", "B", "C"], rows
    assert rows[0][5] == 2 and rows[1][5] == 1 and rows[1][3] == 1
    assert ID_FIX.get(48) == 46
    lists = participant_rows(trials, {1: 1, 2: 2, 3: 8, 4: 9}, experienced, ("A", "B"))
    assert [(r[0], r[2], r[3]) for r in lists][:4] == [
        ("A", 1, "novice"),
        ("A", 2, "novice"),
        ("A", 3, "experienced"),
        ("A", 4, "experienced"),
    ]
    assert all(r[2] != 4 for r in lists if r[0] == "B"), "skipped trial must not be listed"
    assert lists[0][-1] == "yes" and 9 in NO_GAZE_DATA
    assert round(half_cell_deg(747, 435), 1) == 2.4 and round(half_cell_deg(791, 210), 1) == 1.4
    ranking = [
        ("LengthOfLast", 19, 19, 19, 18, 18, 63.0),
        ("Palindrome", 18, 18, 18, 18, 18, 25.1),
        ("Ackerman", 19, 17, 6, 14, 6, 88.4),
        ("InsertSort", 18, 18, 18, 17, 17, 60.4),
    ]
    picked, skipped = pick_codes(ranking, 2)
    assert picked == ["LengthOfLast", "InsertSort"], picked
    assert [n for n, _ in skipped] == ["Palindrome", "Ackerman"], skipped
    print("ok")


# Code A, Code B. Sude, 15 Dec 2026: Palindrome (791x210) replaced by the next snippet in the
# ranking, InsertSort, because its 3x3 cells are too flat for webcam gaze error (DEC-83, DEC-101).
# Code C, Code D (DEC-106, 15 Dec 2026): next snippets that pass both checks in pick_codes().
CHOSEN = ("LengthOfLast", "InsertSort", "ArrayAverage", "DumpSorting")

# Image size in pixels (PNG header, CodeSnippets/Snippets of NoviceVsExpert, commit 4e99950),
# for the snippets near the top of the ranking.
IMAGE_SIZES = {
    "LengthOfLast": (747, 435),
    "Palindrome": (791, 210),
    "InsertSort": (615, 385),
    "ArrayAverage": (593, 310),
    "Power": (593, 185),
    "DumpSorting": (736, 735),
    "CheckIfLettersOnly": (791, 285),
    "IsPrime": (527, 210),
    "SumArray": (538, 235),
    "Vehicle": (626, 510),
    "HeightOfTree": (879, 435),
    "SignChecker": (483, 485),
}
MIN_PER_GROUP = 8  # DEC-106: fewer people per group gives no usable trending path
MAX_GAZE_ERROR_DEG = 2.2  # L2CS fixation error upper bound (DEC-84); half a cell must be larger
# Code panel of DEC-83 on a 1536x864 CSS px view (HP 15.6"): the image is scaled to fit
# 1504x676 px, and 1161 px there span 3 cells of 8.3 degrees each.
PANEL_W, PANEL_H, DEG_PER_PX = 1504, 676, 8.3 / (1161 / 3)


def half_cell_deg(width, height):
    """Half the height of one 3x3 grid cell in degrees after fitting the image into the panel."""
    scale = min(PANEL_W / width, PANEL_H / height)
    return height * scale / 6 * DEG_PER_PX


def pick_codes(rows, count):
    """First `count` snippets of the ranking that pass the group-size and cell-size checks.

    Returns (picked names, list of (name, reason) for snippets skipped on the way).
    """
    picked, skipped = [], []
    for name, _, _, kept_exp, kept_nov, _, _ in rows:
        if len(picked) == count:
            break
        if min(kept_exp, kept_nov) < MIN_PER_GROUP:
            skipped.append((name, f"fewer than {MIN_PER_GROUP} per group"))
        elif name not in IMAGE_SIZES:
            skipped.append((name, "image size not recorded"))
        elif half_cell_deg(*IMAGE_SIZES[name]) <= MAX_GAZE_ERROR_DEG:
            skipped.append((name, f"half cell {half_cell_deg(*IMAGE_SIZES[name]):.1f} deg"))
        else:
            picked.append(name)
    return picked, skipped


def participant_rows(trials, experience, experienced, snippets=CHOSEN):
    """One row per participant who read a chosen snippet without skipping (codes A, B, C, D).

    The last column says if the participant has eye-tracking data (see NO_GAZE_DATA).
    """
    rows = []
    for code, name in zip("ABCD", snippets, strict=False):
        for pid, (seconds, answer) in sorted(trials[name].items()):
            if answer == "Skipped":
                continue
            group = "experienced" if pid in experienced else "novice"
            has_gaze = "no" if pid in NO_GAZE_DATA else "yes"
            rows.append([code, name, pid, group, experience[pid], answer, round(seconds, 1), has_gaze])
    return rows


def main(folder, outdir=None):
    """Print the ranking; with outdir write ranking.csv, groups.csv and code_participants.csv."""
    experience = read_experience(os.path.join(folder, "ProgrammingExperience.csv"))
    logs = list(glob.glob(os.path.join(folder, "**", "*_test_*.csv"), recursive=True))
    trials = read_trials(logs)
    pids = sorted({p for t in trials.values() for p in t})
    experienced, novice, median = split_groups(experience, pids)
    print(f"participants {len(pids)}, median yearsOfProgramming {median}")
    print(f"experienced (> median) {len(experienced)}, novice {len(novice)}")
    rows = rank(trials, experienced, novice)
    for r in rows:
        print(*r, sep="\t", flush=True)
    picked, skipped = pick_codes(rows, len(CHOSEN))
    print("picked by checks:", ", ".join(picked))
    print("skipped:", "; ".join(f"{n} ({why})" for n, why in skipped))
    if picked != list(CHOSEN):
        print("WARNING: CHOSEN differs from the checks above")
    if not outdir:
        return
    tables = {
        "ranking.csv": [["snippet", "seen_exp", "seen_nov", "kept_exp", "kept_nov", "score", "median_s"], *rows],
        "groups.csv": [
            ["participant", "years_of_programming", "group"],
            *[[p, experience[p], "experienced" if p in experienced else "novice"] for p in pids],
        ],
        "code_participants.csv": [
            ["code", "snippet", "participant", "group", "years_of_programming", "answer", "reading_s", "has_gaze"],
            *participant_rows(trials, experience, experienced),
        ],
    }
    for name, table in tables.items():
        with open(os.path.join(outdir, name), "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(table)


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
