"""Draws docs/final/gantt.svg from the two tables in schedule.md (section 5 of the final report).

Run: python3 docs/final/gantt.py
Self-check: python3 docs/final/gantt.py --test
"""

import re
import sys
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
YEAR = 2026
CHART_START = date(YEAR, 10, 7)
WEEKS = 12
LABEL_WIDTH = 515
WEEK_WIDTH = 74
ROW_HEIGHT = 30
HEADER_HEIGHT = 48


def parse_day(text):
    """Turn '7 Oct' into a date of the semester."""
    return datetime.strptime(f"{text.strip()} {YEAR}", "%d %b %Y").date()


def read_rows(markdown):
    """Return (id, name, start, end) for every milestone and task; a milestone has end None."""
    rows = []
    for line in markdown.splitlines():
        match = re.match(r"\| (M\d+|DEC-\d+) (.+?) \| (.+?) \|", line)
        if not match:
            continue
        row_id, name, days = match.groups()
        start, _, end = days.partition("–")
        rows.append((row_id, name, parse_day(start), parse_day(end) if end else None))
    return sorted(rows, key=lambda row: (row[2], row[0][0] != "M", int(row[0].strip("MDEC-"))))


def x_of(day):
    """Horizontal position of a day in the chart."""
    return LABEL_WIDTH + (day - CHART_START).days * WEEK_WIDTH / 7


def week_columns(height):
    """SVG for the weekly background stripes and their dates."""
    parts = []
    for week in range(WEEKS):
        x = LABEL_WIDTH + week * WEEK_WIDTH
        fill = "#edf3fa" if week % 2 == 0 else "#f8fbff"
        day = CHART_START + timedelta(weeks=week)
        parts.append(f'<rect x="{x}" y="{HEADER_HEIGHT}" width="{WEEK_WIDTH}" height="{height}" fill="{fill}"/>')
        parts.append(f'<text x="{x + 4}" y="34" font-size="17">{day.day} {day:%b}</text>')
    return parts


def row_shapes(index, row):
    """SVG for one label and its bar (task) or diamond (milestone)."""
    row_id, name, start, end = row
    middle = HEADER_HEIGHT + index * ROW_HEIGHT + ROW_HEIGHT / 2
    x = x_of(start)
    parts = [
        f'<text x="8" y="{middle + 6}" font-weight="bold">{row_id}</text>',
        f'<text x="92" y="{middle + 6}">{escape(name)}</text>',
    ]
    if end is None:
        parts.append(f'<path fill="#b2471a" d="M{x:.1f} {middle - 10}l10 10 -10 10 -10 -10Z"/>')
    else:
        width = x_of(end) - x
        parts.append(f'<rect rx="4" x="{x:.1f}" y="{middle - 9}" width="{width:.1f}" height="18" fill="#17638b"/>')
    return parts


def draw(rows):
    """Return the whole chart as SVG text."""
    body = len(rows) * ROW_HEIGHT
    width = LABEL_WIDTH + WEEKS * WEEK_WIDTH + 12
    height = HEADER_HEIGHT + body + 8
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/><g font-family="Arial" fill="#162844" font-size="18">',
        *week_columns(body),
    ]
    for index, row in enumerate(rows):
        parts.extend(row_shapes(index, row))
    return "\n".join(parts) + "</g></svg>\n"


def check_dependencies(markdown, rows):
    """Raise ValueError when a task ends before it starts or names an unknown or later input."""
    starts = {row_id: start for row_id, _, start, _ in rows}
    for row_id, _, start, end in rows:
        if end is not None and end <= start:
            raise ValueError(f"{row_id} ends before it starts")
    for line in markdown.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not re.match(r"DEC-\d+ ", cells[0]):
            continue
        task = cells[0].split()[0]
        for needed in cells[3].split(", "):
            if needed not in starts:
                raise ValueError(f"{task} depends on unknown {needed}")
            if starts[needed] > starts[task] and needed.startswith("DEC-"):
                raise ValueError(f"{task} starts before {needed}")


def test():
    """Check the parser and the real schedule."""
    sample = "| M1 Kick-off | 7 Oct | Meeting |\n| DEC-1 Read | 14 Oct – 21 Oct | 1 | M1 | All |"
    rows = read_rows(sample)
    assert rows[0] == ("M1", "Kick-off", date(YEAR, 10, 7), None)
    assert x_of(rows[1][3]) - x_of(rows[1][2]) == WEEK_WIDTH
    check_dependencies(sample, rows)
    schedule = (HERE / "schedule.md").read_text(encoding="utf-8")
    check_dependencies(schedule, read_rows(schedule))
    print("ok")


def main():
    """Write gantt.svg."""
    markdown = (HERE / "schedule.md").read_text(encoding="utf-8")
    rows = read_rows(markdown)
    check_dependencies(markdown, rows)
    (HERE / "gantt.svg").write_text(draw(rows), encoding="utf-8")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
