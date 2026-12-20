"""DEC-104: fixations of every Developer on one code snippet, with an automatic quality check.

  batch_fixations.py --rec rec --out rec/out [--snippet LengthOfLast] [--code-name "Code A"]
  batch_fixations.py --test                          self-check (numpy only)

Reads rec/ParticipantNN/ (experiment_data.csv + the PsychoPy *.log) for every Developer who read the
snippet (experiments/dec-87/code_participants.csv). Per Developer:
  1. psychopy_log.py finds the seconds the snippet was on screen;
  2. I-DT (DEC-84 code, 3 deg, 100 ms, no smoothing) finds the fixations in that window;
  3. each fixation gets the centre of its samples as position on the snippet image.
Writes <out>/fixations.csv (input of convert.py) and <out>/qc.csv (one row per Developer, with flags).
Developers whose folder or files are missing are listed and skipped, so the script can be rerun
while the recordings are still being downloaded.

Next step, merging repeated AOIs while converting:
  convert.py <out>/fixations.csv --size "Code A=747x435" --merge --out <out>/sta
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compare_fixation_methods as methods
import extract_fixations
import psychopy_log

DEFAULT_PARTICIPANTS = HERE.parent / "dec-87" / "code_participants.csv"
DISPERSION_DEG = 3.0  # DEC-84 default, kept for the Tobii data (see docs/dec-104-converter.md)
MIN_INSIDE_IMAGE = 0.95  # share of valid samples on the snippet image (the team's rule)
MIN_VALID_SAMPLES = 0.80  # chosen by the agent, not from the literature; Participant01 had 0.984
FIXATIONS_PER_SECOND = (1.0, 5.0)  # chosen by the agent to catch broken windows; Participant01 had 2.7
MAX_LENGTH_DIFFERENCE_S = 2.0  # window length vs reading time in DEC-87
MAX_ANCHOR_DISAGREEMENT_S = 2.0  # start anchor vs end anchor of psychopy_log.py
FIXATION_FIELDS = ("developer", "code", "group", "x", "y", "duration_ms")
QC_FIELDS = (
    "developer",
    "group",
    "status",
    "window_start_s",
    "window_end_s",
    "anchor",
    "anchor_disagreement_s",
    "samples",
    "valid_share",
    "inside_image_share",
    "fixations",
    "fixations_per_s",
    "length_minus_reading_s",
    "flags",
)


def load_participants(path: Path, code_letter: str) -> list[dict]:
    """Developers who read the code, from DEC-87's table: number, group, reading time in seconds."""
    with path.open(newline="", encoding="utf-8") as source:
        rows = [row for row in csv.DictReader(source) if row["code"] == code_letter]
    return [
        {"number": int(row["participant"]), "group": row["group"], "reading_s": float(row["reading_s"])} for row in rows
    ]


def developer_id(number: int) -> str:
    """Short Developer id used in the output files: 7 -> "P07"."""
    return f"P{number:02d}"


def sample_quality(window: dict[str, np.ndarray], size: tuple[int, int]) -> dict:
    """Share of samples with a valid eye, and share of those inside the snippet image."""
    total = len(window["time"])
    _, points = methods.average_eyes(window)
    inside = 0
    for x, y in points:
        image_x, image_y = extract_fixations.to_image(x, y, *size)
        if 0 <= image_x < size[0] and 0 <= image_y < size[1]:
            inside += 1
    return {
        "samples": total,
        "valid_share": len(points) / total if total else 0.0,
        "inside_image_share": inside / len(points) if len(points) else 0.0,
    }


def quality_flags(row: dict, reading_s: float) -> list[str]:
    """Reasons a Developer needs a manual look (empty list = passed every automatic check)."""
    flags = []
    if row["inside_image_share"] < MIN_INSIDE_IMAGE:
        flags.append("gaze outside image")
    if row["valid_share"] < MIN_VALID_SAMPLES:
        flags.append("few valid samples")
    low, high = FIXATIONS_PER_SECOND
    if not low <= row["fixations_per_s"] <= high:
        flags.append("odd fixation rate")
    if abs(row["length_minus_reading_s"]) > MAX_LENGTH_DIFFERENCE_S:
        flags.append("window length differs from DEC-87 reading time")
    disagreement = row["anchor_disagreement_s"]
    if disagreement is not None and abs(disagreement) > MAX_ANCHOR_DISAGREEMENT_S:
        flags.append("log anchors disagree")
    return flags


def fixation_rows(fixations: list[dict], developer: str, code_name: str, group: str) -> list[dict]:
    """Fixations in the layout convert.py reads."""
    return [
        {
            "developer": developer,
            "code": code_name,
            "group": group,
            "x": f"{fixation['x']:.1f}",
            "y": f"{fixation['y']:.1f}",
            "duration_ms": f"{fixation['duration_ms']:.0f}",
        }
        for fixation in fixations
    ]


def find_files(folder: Path) -> tuple[Path | None, Path | None]:
    """(PsychoPy log, gaze file) of a Developer folder; None for a file that is not there."""
    logs = sorted(folder.glob("*.log"))
    gaze = folder / "experiment_data.csv"
    return (logs[0] if logs else None), (gaze if gaze.exists() else None)


def process(folder: Path, snippet: str, person: dict, code_name: str) -> tuple[list[dict], dict]:
    """Fixations and the quality row of one Developer. Problems end up in the row's status, not as errors."""
    number = person["number"]
    row = {"developer": developer_id(number), "group": person["group"], "status": "ok", "flags": ""}
    log_path, gaze_path = find_files(folder)
    if log_path is None or gaze_path is None:
        missing = "log" if log_path is None else "experiment_data.csv"
        row["status"] = f"missing {missing}" if folder.exists() else "folder not downloaded"
        return [], row
    try:
        window = psychopy_log.find_window(log_path, gaze_path, snippet)
    except psychopy_log.LogError as problem:
        row["status"] = f"no window: {problem}"
        return [], row
    gaze = extract_fixations.read_window(gaze_path, window.start_s, window.end_s)
    fixations = methods.idt_fixations(gaze, DISPERSION_DEG, window.size)
    length = window.end_s - window.start_s
    row.update(
        window_start_s=f"{window.start_s:.2f}",
        window_end_s=f"{window.end_s:.2f}",
        anchor=window.anchor,
        anchor_disagreement_s=window.start_anchor_minus_end_anchor_s,
        fixations=len(fixations),
        fixations_per_s=len(fixations) / length,
        length_minus_reading_s=length - person["reading_s"],
        **sample_quality(gaze, window.size),
    )
    row["flags"] = "; ".join(quality_flags(row, person["reading_s"]))
    return fixation_rows(fixations, row["developer"], code_name, person["group"]), row


def format_qc(row: dict) -> dict:
    """QC row with numbers rounded for the CSV."""
    shown = {}
    for field in QC_FIELDS:
        value = row.get(field, "")
        if isinstance(value, float):
            value = f"{value:.3f}"
        shown[field] = "" if value is None else value
    return shown


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict]) -> None:
    """Write rows with a header line."""
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(args: argparse.Namespace) -> int:
    """Process every Developer, write both CSVs, print a summary."""
    people = load_participants(args.participants, args.code_letter)
    args.out.mkdir(parents=True, exist_ok=True)
    all_fixations, qc_rows = [], []
    for person in people:
        folder = args.rec / f"Participant{person['number']:02d}"
        fixations, row = process(folder, args.snippet, person, args.code_name)
        all_fixations += fixations
        qc_rows.append(format_qc(row))
        print(f"{row['developer']} {row['group']:<11} {row['status']:<22} {row['flags']}", flush=True)
    write_csv(args.out / "fixations.csv", FIXATION_FIELDS, all_fixations)
    write_csv(args.out / "qc.csv", QC_FIELDS, qc_rows)
    done = [row for row in qc_rows if row["status"] == "ok"]
    flagged = [row for row in done if row["flags"]]
    print(
        f"{len(people)} Developers listed, {len(done)} processed, {len(flagged)} flagged, "
        f"{len(people) - len(done)} not processed; {len(all_fixations)} fixations"
    )
    return 0


def self_test() -> int:
    """Check the quality numbers, the flags and the file layout on made-up data (SYNTHETIC)."""
    missing = extract_fixations.I2MC_OPTIONS["missingx"]
    # snippet 300x200 centred on the 1920x1080 screen: x 810..1110, y 440..640
    window = {
        "time": np.array([0.0, 4.0, 8.0, 12.0]),
        "L_X": np.array([900.0, 900.0, 100.0, missing]),
        "L_Y": np.array([500.0, 500.0, 100.0, missing]),
        "R_X": np.array([900.0, 900.0, 100.0, missing]),
        "R_Y": np.array([500.0, 500.0, 100.0, missing]),
    }
    quality = sample_quality(window, (300, 200))
    assert quality == {"samples": 4, "valid_share": 0.75, "inside_image_share": 2 / 3}

    good = {
        "inside_image_share": 0.99,
        "valid_share": 0.98,
        "fixations_per_s": 2.7,
        "length_minus_reading_s": 0.03,
        "anchor": "end",
        "anchor_disagreement_s": -0.56,
    }
    assert quality_flags(good, 90.7) == []
    bad = dict(good, inside_image_share=0.5, valid_share=0.4, fixations_per_s=0.2, anchor="start")
    assert len(quality_flags(bad, 90.7)) == 3
    assert quality_flags(dict(good, length_minus_reading_s=-5.0), 90.7) == [
        "window length differs from DEC-87 reading time"
    ]
    assert quality_flags(dict(good, anchor_disagreement_s=4.0), 90.7) == ["log anchors disagree"]

    assert developer_id(7) == "P07"
    rows = fixation_rows([{"x": 10.04, "y": 20.0, "duration_ms": 251.6}], "P07", "Code A", "novice")
    assert rows == [
        {"developer": "P07", "code": "Code A", "group": "novice", "x": "10.0", "y": "20.0", "duration_ms": "252"}
    ]
    assert (
        format_qc({"developer": "P07", "valid_share": 0.98765, "anchor_disagreement_s": None})["valid_share"] == "0.988"
    )

    # a Developer without a folder is reported, not an error
    row = process(
        HERE / "no-such-folder", "LengthOfLast", {"number": 99, "group": "novice", "reading_s": 60.0}, "Code A"
    )[1]
    assert row["status"] == "folder not downloaded"
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rec", type=Path, default=HERE / "rec", help="folder with ParticipantNN subfolders")
    parser.add_argument(
        "--out",
        type=Path,
        default=HERE / "rec" / "out",
        help="folder for fixations.csv and qc.csv (rec/ is git-ignored)",
    )
    parser.add_argument("--participants", type=Path, default=DEFAULT_PARTICIPANTS, help="DEC-87 code_participants.csv")
    parser.add_argument("--snippet", default="LengthOfLast", help="snippet file name without .png")
    parser.add_argument("--code-letter", default="A", help="code column value in the participants table")
    parser.add_argument("--code-name", default="Code A", help="code name written to fixations.csv")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
