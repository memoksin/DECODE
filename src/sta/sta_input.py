"""Read the DEC-104 converter TSV files: groups, column positions, rows per Developer."""

from pathlib import Path

GROUPS = ("experienced", "novice")
DEVELOPER_COLUMN = 0
AOI_COLUMN = 6


def read_developers(tsv_path: Path) -> tuple[str, dict[str, list[str]]]:
    """Read one converter file.

    Returns:
        The header line, and the rows of each Developer in file order.
    """
    lines = tsv_path.read_text(encoding="utf-8").splitlines()
    developers = {}
    for line in lines[1:]:
        developer = line.split("\t")[DEVELOPER_COLUMN]
        developers.setdefault(developer, []).append(line)
    return lines[0], developers


def sequence_of(rows: list[str]) -> str:
    """AOI letters of one Developer's rows (0 = A)."""
    return "".join(chr(ord("A") + int(row.split("\t")[AOI_COLUMN])) for row in rows)
