"""Self-checks for convert."""

import argparse
import csv
import tempfile
from pathlib import Path

from convert import (
    COLUMNS,
    FIELDS,
    NAMES,
    N,
    cell_index,
    convert,
    edges,
    merge_repeats,
    parse_size,
    read_fixations,
    snap_to_top,
    summary,
    write_files,
)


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
