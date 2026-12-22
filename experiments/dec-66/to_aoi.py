"""DEC-66: fixation list (DEC-84 output) -> 3x3 grid AOI sequence -> STA-DS input file.

  to_aoi.py out.tsv P1=rec/p1-fixations.csv P2=rec/p2-fixations.csv
  to_aoi.py out.tsv P1=rec/p1-fixations.csv --panel 10 5 90 95    code panel in screen %
  to_aoi.py --test                                                 self-check (stdlib only)

Input: fixations.py CSV run with --calib, so it has x_pct, y_pct (percent of screen width/height).
The grid covers the code panel (--panel left top right bottom, screen %; default the whole screen)
and is split into equal cells, AOI 0..8 = A..I row by row, as in experiments/dec-63.
Fixations outside the panel are dropped and counted. Consecutive fixations in one cell are kept as
separate rows: STA-DS merges them itself (getNumberedSequence gives them one number and sums durations).
Use --image-size WIDTH HEIGHT to match DEC-104 rounded pixel boundaries and half-open image bounds.
"""

import argparse
import csv
import sys
from pathlib import Path

STA_COLUMNS = 25  # STA-DS needs at least 25 columns (docs/dec-63-sta-araci.md)
PARTICIPANT_COLUMN, DURATION_COLUMN, AOI_COLUMN = 0, 5, 6


def cell_of(x_pct, y_pct, panel, rows=3, cols=3):
    """Grid cell index (row by row) of a screen point, or None when it is outside the panel.

    Args:
        x_pct: point x in percent of screen width.
        y_pct: point y in percent of screen height.
        panel: (left, top, right, bottom) of the code panel in screen percent.
        rows: grid rows.
        cols: grid columns.
    """
    left, top, right, bottom = panel
    if not (left <= x_pct <= right and top <= y_pct <= bottom):
        return None
    # min(): a point on the right or bottom edge belongs to the last cell, not to a cell past the grid
    col = min(int((x_pct - left) / (right - left) * cols), cols - 1)
    row = min(int((y_pct - top) / (bottom - top) * rows), rows - 1)
    return row * cols + col


def image_band(position, start, end, size):
    """Match DEC-104 rounded third-pixel boundaries in screen coordinates."""
    for band in (1, 2):
        boundary = start + (end - start) * round(band * size / 3) / size
        if position < boundary:
            return band - 1
    return 2


def image_cell(x_pct, y_pct, panel, image_size):
    """Use the displayed code rectangle and the original image size to match DEC-104."""
    left, top, right, bottom = panel
    if not (left <= x_pct < right and top <= y_pct < bottom):
        return None
    width, height = image_size
    return 3 * image_band(y_pct, top, bottom, height) + image_band(x_pct, left, right, width)


def aoi_sequence(fixations, panel, image_size=None):
    """Map fixation dicts (x_pct, y_pct, dur_ms) to [(aoi, dur_ms)]; returns (sequence, dropped count).

    Raises:
        ValueError: a row has a missing or non-numeric value (message names the row, 1 = first data row).
    """
    sequence, dropped = [], 0
    for row_number, fixation in enumerate(fixations, 1):
        try:
            x_pct, y_pct = float(fixation["x_pct"]), float(fixation["y_pct"])
            duration = round(float(fixation["dur_ms"]))
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"row {row_number}: {error!r}") from error
        aoi = image_cell(x_pct, y_pct, panel, image_size) if image_size else cell_of(x_pct, y_pct, panel)
        if aoi is None:
            dropped += 1
        else:
            sequence.append((aoi, duration))
    return sequence, dropped


def sta_lines(sequences):
    """Lines of one STA-DS input file: a header, then one line per fixation.

    Args:
        sequences: {participant: [(aoi, dur_ms)]}.
    """
    lines = ["\t".join(f"c{i}" for i in range(STA_COLUMNS))]
    for participant, sequence in sequences.items():
        for aoi, duration in sequence:
            fields = ["0"] * STA_COLUMNS
            fields[PARTICIPANT_COLUMN] = participant
            fields[DURATION_COLUMN] = str(duration)
            fields[AOI_COLUMN] = str(aoi)
            lines.append("\t".join(fields))
    return lines


def read_fixations(path):
    """Rows of a fixations.py CSV; stops with a clear error when it is missing or has no screen columns."""
    try:
        with open(path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
    except OSError as error:
        sys.exit(f"{path}: {error.strerror}")
    if not {"x_pct", "y_pct", "dur_ms"} <= set(reader.fieldnames or []):
        sys.exit(f"{path}: needs x_pct, y_pct, dur_ms; run fixations.py with --calib first")
    return rows


def parse_input(text):
    """'P1=path.csv' -> ('P1', Path); the participant id must not be empty."""
    participant, separator, path = text.partition("=")
    if not separator or not participant or not path:
        raise argparse.ArgumentTypeError(f"expected PARTICIPANT=path.csv, got {text!r}")
    if participant != "".join(participant.split()):
        raise argparse.ArgumentTypeError(f"participant id must not contain spaces or tabs: {participant!r}")
    return participant, Path(path)


def self_test():
    """Check cells, edges, dropped points and the STA-DS line layout."""
    full = (0, 0, 100, 100)
    assert cell_of(10, 10, full) == 0
    assert cell_of(50, 50, full) == 4
    assert cell_of(100, 100, full) == 8  # bottom-right edge stays in the last cell
    assert cell_of(90, 10, full) == 2 and cell_of(10, 90, full) == 6
    assert cell_of(5, 50, (10, 0, 90, 100)) is None
    offset_panel = (10, 20, 70, 80)  # 20 x 20 % cells
    assert cell_of(29, 21, offset_panel) == 0 and cell_of(31, 41, offset_panel) == 4
    assert cell_of(70, 80, offset_panel) == 8

    image = (791, 210)
    assert image_cell(100, 50, full, image) is None
    assert image_cell(50, 100, full, image) is None
    assert image_cell(263.9 * 100 / 791, 0, full, image) == 0
    assert image_cell(264 * 100 / 791, 0, full, image) == 1
    assert image_cell(527 * 100 / 791, 50, full, image) == 5
    assert image_cell(10, 20, offset_panel, image) == 0
    assert image_cell(69, 79, offset_panel, image) == 8

    fixations = [
        {"x_pct": "10", "y_pct": "10", "dur_ms": "200.0"},
        {"x_pct": "-5", "y_pct": "50", "dur_ms": "150"},
        {"x_pct": "60", "y_pct": "95", "dur_ms": "249.6"},
    ]
    sequence, dropped = aoi_sequence(fixations, full)
    assert sequence == [(0, 200), (7, 250)] and dropped == 1, (sequence, dropped)

    lines = sta_lines({"P1": sequence})
    assert len(lines) == 3 and all(len(line.split("\t")) == STA_COLUMNS for line in lines)
    assert lines[2].split("\t")[:7] == ["P1", "0", "0", "0", "0", "250", "7"]
    assert parse_input("P1=a.csv") == ("P1", Path("a.csv"))
    for bad_input in ("a.csv", "=a.csv", "P 1=a.csv"):
        try:
            parse_input(bad_input)
        except argparse.ArgumentTypeError:
            continue
        raise AssertionError(bad_input)
    try:
        aoi_sequence([{"x_pct": "x", "y_pct": "1", "dur_ms": "1"}], full)
    except ValueError as error:
        assert "row 1" in str(error)
    else:
        raise AssertionError("non-numeric x_pct passed")
    print("ok")


def main():
    """Parse arguments, convert every participant's fixations, write one STA-DS file."""
    if "--test" in sys.argv:
        self_test()
        return
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path, help="STA-DS input file to write (.tsv)")
    parser.add_argument("inputs", nargs="+", type=parse_input, help="PARTICIPANT=fixations.csv")
    parser.add_argument("--panel", nargs=4, type=float, default=(0, 0, 100, 100), metavar=("L", "T", "R", "B"))
    parser.add_argument("--image-size", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"), help="DEC-104 image pixels")
    args = parser.parse_args()
    if args.image_size and min(args.image_size) < 3:
        parser.error("--image-size needs at least 3 pixels on each axis")
    left, top, right, bottom = args.panel
    if not (left < right and top < bottom):
        parser.error("--panel needs left < right and top < bottom")

    participants = [participant for participant, _ in args.inputs]
    if len(set(participants)) != len(participants):
        parser.error("each participant id may appear only once")

    sequences = {}
    for participant, path in args.inputs:
        try:
            sequence, dropped = aoi_sequence(read_fixations(path), args.panel, args.image_size)
        except ValueError as error:
            sys.exit(f"{path}: {error}")
        sequences[participant] = sequence
        letters = "".join(chr(ord("A") + aoi) for aoi, _ in sequence)
        print(f"{participant}: {len(sequence)} fixations, {dropped} outside panel, {letters}")
    # no trailing newline: STA-DS would read an empty record (docs/dec-63-sta-araci.md)
    # newline="\n": Windows would write \r\n otherwise (the team uses Windows)
    args.output.write_text("\n".join(sta_lines(sequences)), encoding="utf-8", newline="\n")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
