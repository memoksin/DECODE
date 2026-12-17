"""DEC-104: convert dataset fixations into STA-DS input files, one per code x group.

  convert.py fixations.csv --size "Code A=800x600" [--size ...] [--out out_dir]
  convert.py --test                       self-check (stdlib only, no files kept)

Input CSV (header required), rows in time order per Developer:
  developer, code, group, x, y, duration_ms
  group is "novice" or "experienced"; x, y are pixels of the code image (origin top-left).

Each fixation is mapped to a cell of a 3x3 grid on the code image, A-I row by row
(same cells as experiments/dec-64/grid.py). Fixations outside the image are skipped and counted.

Output: <out>/<code>_<group>.tsv in the STA-DS participant-based format (see docs/dec-63-sta-araci.md):
first line a header, 25 tab-separated columns, column 0 = Developer, 5 = duration (ms), 6 = AOI index (A=0 .. I=8),
all other columns 0 (columns 15-24 are filters; 0 = no filtering), no trailing newline.
Consecutive fixations in the same cell are kept as separate rows (not merged).
"""

import argparse
import csv
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

N = 3
NAMES = "ABCDEFGHI"
COLUMNS = 25
GROUPS = ("novice", "experienced")
FIELDS = ("developer", "code", "group", "x", "y", "duration_ms")


def edges(size: int, n: int = N) -> list[int]:
    """n+1 edge positions from 0 to size, rounded to whole pixels (as in dec-64/grid.py)."""
    return [round(i * size / n) for i in range(n + 1)]


def cell_index(x: float, y: float, width: int, height: int) -> int | None:
    """Grid cell 0..8 (A..I) for a point, or None when it lies outside the image."""
    if not (0 <= x < width and 0 <= y < height):
        return None
    xs, ys = edges(width), edges(height)
    col = next(c for c in range(N) if x < xs[c + 1])
    row = next(r for r in range(N) if y < ys[r + 1])
    return row * N + col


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


def convert(rows: list[dict], sizes: dict[str, tuple[int, int]]) -> tuple[dict, dict]:
    """Group fixations into STA-DS records per (code, group); also count skipped fixations per reason."""
    records = defaultdict(list)
    skipped = defaultdict(int)
    for row in rows:
        code = row["code"]
        if code not in sizes:
            skipped[f"no --size for {code!r}"] += 1
            continue
        width, height = sizes[code]
        aoi = cell_index(float(row["x"]), float(row["y"]), width, height)
        if aoi is None:
            skipped["outside the image"] += 1
            continue
        records[(code, row["group"])].append((row["developer"], round(float(row["duration_ms"])), aoi))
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
    args = parser.parse_args()
    sizes = {code: (w, h) for code, w, h in args.size}
    records, skipped = convert(read_fixations(args.fixations), sizes)
    summary(records, skipped, write_files(records, args.out))


if __name__ == "__main__":
    main()
