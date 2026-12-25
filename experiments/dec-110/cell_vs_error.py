"""DEC-110: how big is one grid cell in degrees for 2x2, 3x3 and 4x4, next to the webcam gaze error?

  cell_vs_error.py          print one Markdown table
  cell_vs_error.py --test   self-check (stdlib only)

Same geometry as DEC-101 (experiments/dec-101/cell_size.py): the cell size in cm is turned into a visual angle
at the measured eye-to-screen distance. The grid covers the code image, which DEC-83 measured as 76 % of the
viewport width and 78 % of its height for Code A (HP 15.6", 125 % scale, 60 cm).

A fixation can only move to a neighbouring cell when the gaze error reaches half a cell, so the table compares
each error with half the cell height (the smaller side).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dec-101"))

from cell_size import SCREENS, visual_angle_deg

SCREEN_NAME = 'HP ProBook 15.6" (DEC-39), 60 cm'
CODE_WIDTH_SHARE = 0.76  # Code A image width / viewport width, DEC-83
CODE_HEIGHT_SHARE = 0.78  # Code A image height / viewport height, DEC-83
GRID_SIZES = (2, 3, 4)
# L2CS fixation median errors in degrees, from DEC-84 (two recordings)
GAZE_ERRORS = (1.8, 2.2)


def cell_angles(grid: int) -> tuple[float, float]:
    """Width and height in degrees of one cell when a grid x grid layout covers the Code A image."""
    screen = SCREENS[SCREEN_NAME]
    cell_width_cm = screen["width_cm"] * CODE_WIDTH_SHARE / grid
    cell_height_cm = screen["height_cm"] * CODE_HEIGHT_SHARE / grid
    return (
        visual_angle_deg(cell_width_cm, screen["distance_cm"]),
        visual_angle_deg(cell_height_cm, screen["distance_cm"]),
    )


def table_rows() -> list[str]:
    """One Markdown row per grid size: cell size, half cell height, and whether each error is below it."""
    rows = []
    for grid in GRID_SIZES:
        width_deg, height_deg = cell_angles(grid)
        half_height = height_deg / 2
        verdicts = ["evet" if error < half_height else "hayır" for error in GAZE_ERRORS]
        rows.append(
            f"| {grid}×{grid} | {width_deg:.1f}° × {height_deg:.1f}° | {half_height:.1f}° "
            f"| {verdicts[0]} | {verdicts[1]} |"
        )
    return rows


def self_test() -> int:
    """Check against the DEC-83 value for 3x3 (8.3 x 4.8 degrees) and the trend across grid sizes."""
    width_deg, height_deg = cell_angles(3)
    assert abs(width_deg - 8.3) < 0.2 and abs(height_deg - 4.8) < 0.2, (width_deg, height_deg)
    assert cell_angles(2)[1] > cell_angles(3)[1] > cell_angles(4)[1]
    assert len(table_rows()) == len(GRID_SIZES)
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        return self_test()
    print(f"{SCREEN_NAME}, grid = Code A görseli (ekranın %76 × %78'i)")
    print()
    print(
        f"| Grid | Hücre | Yarım hücre yüksekliği | Hata {GAZE_ERRORS[0]}° < yarım hücre "
        f"| Hata {GAZE_ERRORS[1]}° < yarım hücre |"
    )
    print("|---|---|---|---|---|")
    print("\n".join(table_rows()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
