"""DEC-104: convert dataset fixations into STA-DS input files, one per code x group.

  convert.py fixations.csv --size "Code A=800x600" [--size ...] [--out out_dir] [--merge] [--snap-top PX] [--grid N]
  convert.py --test                       self-check (stdlib only, no files kept)

Input CSV (header required), rows in time order per Developer:
  developer, code, group, x, y, duration_ms
  group is "novice" or "experienced"; x, y are pixels of the code image (origin top-left).

Each fixation is mapped to a cell of an N x N grid on the code image, row by row: A-I for the default
3x3 (same cells as experiments/dec-64/grid.py), A-D for 2x2, A-P for 4x4 (--grid N, DEC-110).
Fixations outside the image are skipped and counted.

Output: <out>/<code>_<group>.tsv in the STA-DS participant-based format (see docs/dec-63-sta-araci.md):
first line a header, 25 tab-separated columns, column 0 = Developer, 5 = duration (ms), 6 = AOI index (A=0 .. I=8 for 3x3),
all other columns 0 (columns 15-24 are filters; 0 = no filtering), no trailing newline.
Consecutive fixations in the same cell are kept as separate rows, unless --merge is given: then each run
of fixations of one Developer in the same cell becomes one row whose duration is the sum of the run
(the gaps between the fixations are not counted). Fixations skipped as outside the image are removed
before merging, so A, outside, A becomes one A row.

--snap-top PX keeps fixations that lie up to PX pixels above the image (and inside its width) by placing
them on the image's top edge, so they count in the top row (A, B, C). Without it they are skipped as
outside. Some Developers' gaze sits above the first code line (DEC-104 note, 21 Dec 2026); the
distance is a sensitivity choice, not a measured correction.
"""

import argparse
import csv
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

N = 3
GRID_SIZES = (2, 3, 4)
NAMES = "ABCDEFGHIJKLMNOP"  # enough for the largest grid (4x4 = 16 cells)
COLUMNS = 25
GROUPS = ("novice", "experienced")
FIELDS = ("developer", "code", "group", "x", "y", "duration_ms")


def edges(size: int, n: int = N) -> list[int]:
    """n+1 edge positions from 0 to size, rounded to whole pixels (as in dec-64/grid.py)."""
    return [round(i * size / n) for i in range(n + 1)]


def cell_index(x: float, y: float, width: int, height: int, grid: int = N) -> int | None:
    """Cell number (0 = A, row by row) in a grid x grid layout, or None when the point is outside the image."""
    if not (0 <= x < width and 0 <= y < height):
        return None
    xs, ys = edges(width, grid), edges(height, grid)
    col = next(c for c in range(grid) if x < xs[c + 1])
    row = next(r for r in range(grid) if y < ys[r + 1])
    return row * grid + col


def parse_size(text: str) -> tuple[str, int, int]:
    """'Code A=800x600' -> ('Code A', 800, 600)."""
    code, _, dims = text.rpartition("=")
    width, _, height = dims.lower().partition("x")
    if not code or not width.isdigit() or not height.isdigit():
        raise argparse.ArgumentTypeError(f"expected CODE=WIDTHxHEIGHT, got {text!r}")
    if int(width) == 0 or int(height) == 0:
        # A zero side would put every fixation "outside the image" and drop them all.
        raise argparse.ArgumentTypeError(f"width and height must be above 0, got {text!r}")
    return code, int(width), int(height)


def read_fixations(path: Path) -> list[dict]:
    """Rows of the input CSV, checked for the required columns and group names."""
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [name for name in FIELDS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        rows = list(reader)
    for line, row in enumerate(rows, start=2):
        if row["group"] not in GROUPS:
            raise ValueError(f"{path}:{line}: group must be one of {GROUPS}, got {row['group']!r}")
        if "\t" in row["developer"]:
            raise ValueError(f"{path}:{line}: developer id contains a tab")
    return rows


def merge_repeats(records: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Merge consecutive records of one Developer in the same cell; durations add up."""
    merged = []
    for developer, duration, aoi in records:
        if merged and merged[-1][0] == developer and merged[-1][2] == aoi:
            merged[-1] = (developer, merged[-1][1] + duration, aoi)
        else:
            merged.append((developer, duration, aoi))
    return merged


def snap_to_top(x: float, y: float, width: int, snap_top: int) -> float:
    """Image y of a fixation: 0 when it lies up to snap_top pixels above the image and inside its width."""
    if snap_top > 0 and 0 <= x < width and -snap_top <= y < 0:
        return 0.0
    return y


def convert(
    rows: list[dict], sizes: dict[str, tuple[int, int]], merge: bool = False, snap_top: int = 0, grid: int = N
) -> tuple[dict, dict]:
    """Group fixations into STA-DS records per (code, group); also count skipped fixations per reason.

    With merge=True, consecutive fixations of one Developer in the same cell become one record.
    With snap_top > 0, fixations up to that many pixels above the image count in the top row.
    grid is the number of cells per side (2, 3 or 4).
    """
    if grid not in GRID_SIZES:
        raise ValueError(f"grid must be one of {GRID_SIZES}, got {grid}")
    records = defaultdict(list)
    skipped = defaultdict(int)
    for row in rows:
        code = row["code"]
        if code not in sizes:
            skipped[f"no --size for {code!r}"] += 1
            continue
        width, height = sizes[code]
        y = snap_to_top(float(row["x"]), float(row["y"]), width, snap_top)
        aoi = cell_index(float(row["x"]), y, width, height, grid)
        if aoi is None:
            skipped["outside the image"] += 1
            continue
        records[(code, row["group"])].append((row["developer"], round(float(row["duration_ms"])), aoi))
    if merge:
        records = {key: merge_repeats(recs) for key, recs in records.items()}
    return dict(records), dict(skipped)


def sta_lines(records: list[tuple[str, int, int]]) -> list[str]:
    """Header plus one tab-separated line per fixation, in STA-DS column layout."""
    lines = ["\t".join(f"c{i}" for i in range(COLUMNS))]
    for developer, duration, aoi in records:
        fields = ["0"] * COLUMNS
        fields[0], fields[5], fields[6] = developer, str(duration), str(aoi)
        lines.append("\t".join(fields))
    return lines


def write_files(records: dict, out: Path) -> list[Path]:
    """Write <code>_<group>.tsv for every (code, group); no trailing newline (STA-DS reads it as a record)."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for (code, group), recs in sorted(records.items()):
        path = out / f"{code.replace(' ', '_')}_{group}.tsv"
        path.write_text("\n".join(sta_lines(recs)), encoding="utf-8", newline="\n")
        written.append(path)
    return written


def summary(records: dict, skipped: dict, written: list[Path]) -> None:
    """Print what was written and what was skipped."""
    for (code, group), recs in sorted(records.items()):
        developers = len({r[0] for r in recs})
        sequence = "".join(NAMES[r[2]] for r in recs[:20])
        print(f"{code} / {group}: {developers} Developer(s), {len(recs)} fixations, first AOIs {sequence}")
    for reason, count in skipped.items():
        print(f"skipped {count} fixation(s): {reason}")
    for path in written:
        print("wrote", path)


def test() -> None:
    """Self-check with synthetic fixations; prints the files it writes into a temp folder."""
    assert edges(100) == [0, 33, 67, 100]
    assert cell_index(0, 0, 100, 60) == 0  # A, top-left corner
    assert cell_index(33, 0, 100, 60) == 1  # B, left edge of B is inclusive
    assert cell_index(32.9, 19.9, 100, 60) == 0  # A
    assert cell_index(99, 59, 100, 60) == 8  # I
    assert cell_index(50, 30, 100, 60) == 4  # E
    assert cell_index(100, 30, 100, 60) is None  # right edge is outside
    assert cell_index(-1, 30, 100, 60) is None
    assert parse_size("Code A=800x600") == ("Code A", 800, 600)
    for bad_size in ("Code A=0x600", "Code A=800x0", "Code A=0x0"):
        try:
            parse_size(bad_size)
        except argparse.ArgumentTypeError:
            continue
        raise AssertionError(f"{bad_size!r} should be rejected")

    # SYNTHETIC: centre points of cells, durations made up. Not real data.
    centres = {name: (100 * (i % N) + 50, 100 * (i // N) + 50) for i, name in enumerate(NAMES)}
    plan = [
        ("N1", "novice", "ABCDEF"),
        ("N2", "novice", "ABDE"),
        ("E1", "experienced", "AEI"),
        ("E2", "experienced", "AEHI"),
    ]

    def row(developer, code, group, x, y, duration):
        """One input CSV row as a dict of strings."""
        return dict(zip(FIELDS, (developer, code, group, str(x), str(y), str(duration)), strict=True))

    rows = []
    for developer, group, seq in plan:
        for k, aoi in enumerate(seq):
            rows.append(row(developer, "Code A", group, *centres[aoi], 200 + 10 * k))
    rows.append(row("E2", "Code A", "experienced", 350, 10, 100))  # outside the 300x300 image
    rows.append(row("E2", "Code B", "experienced", 10, 10, 100))  # code without --size

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "fixations.csv"
        with src.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        records, skipped = convert(read_fixations(src), {"Code A": (300, 300)})
        assert skipped == {"outside the image": 1, "no --size for 'Code B'": 1}
        written = write_files(records, Path(tmp) / "out")
        summary(records, skipped, written)
        assert [p.name for p in written] == ["Code_A_experienced.tsv", "Code_A_novice.tsv"]
        text = written[1].read_text(encoding="utf-8")
        assert not text.endswith("\n")
        lines = text.split("\n")
        assert len(lines) == 1 + 6 + 4
        assert all(len(line.split("\t")) == COLUMNS for line in lines)
        first = lines[1].split("\t")
        assert (first[0], first[5], first[6]) == ("N1", "200", "0")
        seq = "".join(NAMES[int(line.split("\t")[6])] for line in lines[1:] if line.startswith("N2\t"))
        assert seq == "ABDE"
    assert merge_repeats([("N1", 100, 0), ("N1", 150, 0), ("N1", 90, 1), ("N1", 80, 0), ("N2", 70, 0)]) == [
        ("N1", 250, 0),
        ("N1", 90, 1),
        ("N1", 80, 0),
        ("N2", 70, 0),  # same cell as the row above but another Developer: not merged
    ]
    # SYNTHETIC: three fixations in A with one outside the image between the last two
    repeated = [
        row("R1", "Code A", "novice", 50, 50, 100),
        row("R1", "Code A", "novice", 60, 60, 120),
        row("R1", "Code A", "novice", 350, 10, 90),
        row("R1", "Code A", "novice", 70, 70, 80),
        row("R1", "Code A", "novice", 150, 150, 60),
    ]
    merged_records, _ = convert(repeated, {"Code A": (300, 300)}, merge=True)
    assert merged_records[("Code A", "novice")] == [("R1", 300, 0), ("R1", 60, 4)]
    assert snap_to_top(10, -30, 300, 50) == 0.0
    assert snap_to_top(10, -80, 300, 50) == -80  # too far above
    assert snap_to_top(350, -30, 300, 50) == -30  # beside the image, not above it
    assert snap_to_top(10, -30, 300, 0) == -30  # off by default
    above = [row("S1", "Code A", "novice", 250, -20, 100), row("S1", "Code A", "novice", 250, 50, 100)]
    kept, skipped_above = convert(above, {"Code A": (300, 300)})
    assert kept[("Code A", "novice")] == [("S1", 100, 2)] and skipped_above == {"outside the image": 1}
    snapped, skipped_none = convert(above, {"Code A": (300, 300)}, snap_top=40)
    assert snapped[("Code A", "novice")] == [("S1", 100, 2), ("S1", 100, 2)] and skipped_none == {}

    # grid size (DEC-110): the same point lands in different cells; 3 stays the default
    assert cell_index(299, 299, 300, 300, 2) == 3  # D, last cell of 2x2
    assert cell_index(299, 299, 300, 300, 4) == 15  # P, last cell of 4x4
    assert cell_index(160, 10, 300, 300, 2) == 1  # B
    assert cell_index(160, 10, 300, 300, 4) == 2  # C
    assert cell_index(160, 10, 300, 300) == cell_index(160, 10, 300, 300, 3) == 1
    assert edges(100, 2) == [0, 50, 100] and edges(100, 4) == [0, 25, 50, 75, 100]
    corner = [row("G1", "Code A", "novice", 290, 290, 100)]
    assert convert(corner, {"Code A": (300, 300)}, grid=4)[0][("Code A", "novice")] == [("G1", 100, 15)]
    try:
        convert(corner, {"Code A": (300, 300)}, grid=5)
    except ValueError:
        pass
    else:
        raise AssertionError("grid=5 should be refused")
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    if "--test" in sys.argv:
        test()
        return
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fixations", type=Path, help="input CSV")
    parser.add_argument(
        "--size", type=parse_size, action="append", required=True, help="CODE=WIDTHxHEIGHT, once per code"
    )
    parser.add_argument("--out", type=Path, default=Path("out"), help="output folder (default: out)")
    parser.add_argument("--merge", action="store_true", help="merge consecutive fixations in the same cell")
    parser.add_argument(
        "--snap-top", type=int, default=0, metavar="PX", help="count fixations up to PX above the image"
    )
    parser.add_argument("--grid", type=int, default=N, choices=GRID_SIZES, help="cells per side (default: 3)")
    args = parser.parse_args()
    sizes = {code: (w, h) for code, w, h in args.size}
    records, skipped = convert(
        read_fixations(args.fixations), sizes, merge=args.merge, snap_top=args.snap_top, grid=args.grid
    )
    summary(records, skipped, write_files(records, args.out))


if __name__ == "__main__":
    main()
