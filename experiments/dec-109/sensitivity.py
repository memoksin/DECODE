"""DEC-109: how much does the accuracy change when the start of the code window moves a little?

  sensitivity.py [--rec rec] [--code B]
  sensitivity.py --test                          self-check (numpy only)

The moment the code appeared is known only to a fraction of a second: the DEC-104 windows and the event
times of the dataset authors differ by about 0.4 s. A stable method should give almost the same accuracy
for every plausible window. This script moves all windows from -0.5 s to +0.5 s and repeats the
leave-one-out run with every method.
"""

import argparse
import sys
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / folder) for folder in ("dec-104",)]

import batch_fixations as batch
import compare_fixation_methods as methods
import extract_fixations
import permutation
import psychopy_log

SHIFTS_S = [step / 20 for step in range(-10, 11)]
MARGIN_S = 0.9  # samples read around the window; fetch_windows.py keeps at least 1 s


def cut(samples: dict[str, np.ndarray], first_ms: float, last_ms: float) -> dict[str, np.ndarray]:
    """Samples between two times."""
    keep = (samples["time"] >= first_ms) & (samples["time"] < last_ms)
    return {name: values[keep] for name, values in samples.items()}


def load_recordings(rec: Path, code: str) -> list[dict]:
    """Samples around the code window of every Developer that has gaze data."""
    snippet = permutation.select_code(code)
    recordings = []
    for person in batch.load_participants(batch.DEFAULT_PARTICIPANTS, code):
        log, gaze = batch.find_files(rec / f"Participant{person['number']:02d}")
        if log is None or gaze is None:
            continue
        window = psychopy_log.find_window(log, gaze, snippet)
        samples = extract_fixations.read_window(gaze, window.start_s - MARGIN_S, window.end_s + MARGIN_S)
        recordings.append(
            {
                "developer": batch.developer_id(person["number"]),
                "group": person["group"],
                "samples": samples,
                "length_s": window.end_s - window.start_s,
            }
        )
    return recordings


def shifted_fixations(recordings: list[dict], shift_s: float) -> list[dict]:
    """Fixations of all Developers when every window moves by the same time."""
    rows = []
    for recording in recordings:
        first_ms = 1000 * (MARGIN_S + shift_s)
        window = cut(recording["samples"], first_ms, first_ms + 1000 * recording["length_s"])
        fixations = methods.idt_fixations(window, batch.DISPERSION_DEG, permutation.IMAGE_SIZE)
        rows += batch.fixation_rows(fixations, recording["developer"], permutation.CODE_NAME, recording["group"])
    return rows


def run(rec: Path, code: str) -> None:
    """Print the correct answers per shift, then the range of every method."""
    recordings = load_recordings(rec, code)
    columns = [(variant, method) for variant in permutation.VARIANTS for method in permutation.METHODS]
    print("| Shift (s) | " + " | ".join(f"{variant}, {method}" for variant, method in columns) + " |")
    print("|---|" + "---|" * len(columns))
    totals = {column: [] for column in columns}
    for shift in SHIFTS_S:
        fixations = shifted_fixations(recordings, shift)
        for variant, snap_top in permutation.VARIANTS.items():
            groups = permutation.load_groups(fixations, snap_top)
            for method, classify in permutation.METHODS.items():
                totals[variant, method].append(permutation.count_correct(classify(groups)))
        print(f"| {shift:+.2f} | " + " | ".join(str(totals[column][-1]) for column in columns) + " |", flush=True)
    for (variant, method), values in totals.items():
        print(f"{variant}, {method}: lowest {min(values)}, median {median(values)}, highest {max(values)}")


def self_test() -> None:
    """Check the cut and that a shift moves a fixation out of the window (SYNTHETIC)."""
    times = np.arange(0.0, 2800.0, 4.0)
    x = np.where(times < 1100, 960.0, 700.0)
    samples = {"time": times, "L_X": x, "R_X": x, "L_Y": np.full_like(x, 540.0), "R_Y": np.full_like(x, 540.0)}
    assert len(cut(samples, 100, 200)["time"]) == 25
    recordings = [{"developer": "P01", "group": "novice", "samples": samples, "length_s": 1.0}]
    assert len(shifted_fixations(recordings, 0.0)) == 2
    assert len(shifted_fixations(recordings, 0.3)) == 1
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rec", type=Path, default=HERE / "rec")
    parser.add_argument("--code", choices=permutation.CODES, default="A", help="code letter (DEC-87)")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    else:
        run(args.rec, args.code)


if __name__ == "__main__":
    main()
