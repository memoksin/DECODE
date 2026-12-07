"""DEC-87: pick the Java snippets read by the most participants in both groups.

Data: Peitek et al. (2022) raw data, OSF https://osf.io/4hjbd (folder raw_data/).
Only the small files are needed: ProgrammingExperience.csv and each participant's
PsychoPy log (<id>_test_<date>.csv). Eye-tracking and EEG files are not read.

Groups: experienced = yearsOfProgramming above the median of all participants, else novice.
A trial counts when the snippet was shown and the answer was not "Skipped".
Score of a snippet = min(experienced count, novice count); ties: total count, then median
reading time (code on screen until the input screen appears).

Run:  python3 experiments/dec-87/select_code.py <raw_data folder> [out.csv]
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
    print("ok")


def main(folder, out=None):
    """Print the ranking and optionally write it as CSV (counts only, no personal data)."""
    experience = read_experience(os.path.join(folder, "ProgrammingExperience.csv"))
    logs = [p for p in glob.glob(os.path.join(folder, "**", "*_test_*.csv"), recursive=True)]
    trials = read_trials(logs)
    pids = sorted({p for t in trials.values() for p in t})
    experienced, novice, median = split_groups(experience, pids)
    print(f"participants {len(pids)}, median yearsOfProgramming {median}")
    print(f"experienced (> median) {len(experienced)}, novice {len(novice)}")
    header = ["snippet", "seen_exp", "seen_nov", "kept_exp", "kept_nov", "score", "median_s"]
    rows = rank(trials, experienced, novice)
    for r in rows:
        print(*r, sep="\t", flush=True)
    if out:
        with open(out, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([header, *rows])


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
