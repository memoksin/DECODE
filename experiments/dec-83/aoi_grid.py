"""DEC-83: write the 3x3 AOI cell bounds of each code snippet image to aoi-grid.json.

Cells A-I are equal thirds of the snippet image, row by row (A B C / D E F / G H I). Bounds are given
in image pixels and in percent of the image, so they hold at any screen size: code-view.html scales the
image with its aspect ratio kept, and a gaze point in percent of the code panel falls in the same cell.

    python aoi_grid.py           write aoi-grid.json next to this file
    python aoi_grid.py --test    self-check (stdlib only)
"""

import argparse
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRID_SIZE = 3
CELL_NAMES = "ABCDEFGHI"

# Snippets chosen in DEC-87 (docs/dec-87-kod-secimi.md). Source: Peitek et al. (2022),
# github.com/brains-on-code/NoviceVsExpert, commit 4e99950, CodeSnippets/Snippets, CC BY-SA 4.0.
SNIPPETS = {"A": "LengthOfLast", "B": "Palindrome"}


def png_size(path):
    """Width and height of a PNG file, read from its IHDR header."""
    header = Path(path).read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG file")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def grid_cells(width, height):
    """The 9 cells of a width x height image: name, bounds in px (rounded) and in percent (2 decimals)."""
    cells = []
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            x_fractions = (col / GRID_SIZE, (col + 1) / GRID_SIZE)
            y_fractions = (row / GRID_SIZE, (row + 1) / GRID_SIZE)
            cells.append(
                {
                    "name": CELL_NAMES[row * GRID_SIZE + col],
                    "px": [
                        round(x_fractions[0] * width),
                        round(y_fractions[0] * height),
                        round(x_fractions[1] * width),
                        round(y_fractions[1] * height),
                    ],
                    "pct": [
                        round(100 * x_fractions[0], 2),
                        round(100 * y_fractions[0], 2),
                        round(100 * x_fractions[1], 2),
                        round(100 * y_fractions[1], 2),
                    ],
                }
            )
    return cells


def cell_at(x_pct, y_pct):
    """Name of the cell holding a point given in percent of the code panel; None outside the panel."""
    if not (0 <= x_pct <= 100 and 0 <= y_pct <= 100):
        return None
    col = min(int(x_pct / 100 * GRID_SIZE), GRID_SIZE - 1)
    row = min(int(y_pct / 100 * GRID_SIZE), GRID_SIZE - 1)
    return CELL_NAMES[row * GRID_SIZE + col]


def build():
    """AOI grid for every snippet, as a dict ready for JSON."""
    snippets = {}
    for key, name in SNIPPETS.items():
        width, height = png_size(HERE / "code" / f"{name}.png")
        snippets[key] = {
            "name": name,
            "image": f"code/{name}.png",
            "width": width,
            "height": height,
            "cells": grid_cells(width, height),
        }
    return {
        "grid": "3x3, equal thirds, row by row (A B C / D E F / G H I)",
        "bounds": "[x1, y1, x2, y2]; px = image pixels, pct = percent of image",
        "snippets": snippets,
    }


def self_test():
    """Check the cells on hand-computed values."""
    cells = grid_cells(747, 435)
    assert [cell["name"] for cell in cells] == list(CELL_NAMES)
    assert cells[0]["px"] == [0, 0, 249, 145]
    assert cells[8]["px"] == [498, 290, 747, 435]
    assert cells[4]["pct"] == [33.33, 33.33, 66.67, 66.67]
    # cells touch: right edge of A is left edge of B
    assert cells[0]["px"][2] == cells[1]["px"][0]
    assert cell_at(10, 10) == "A" and cell_at(50, 50) == "E" and cell_at(100, 100) == "I"
    assert cell_at(66.7, 10) == "C" and cell_at(-1, 50) is None
    print("ok")


def main():
    """Parse arguments, then write aoi-grid.json or run the self-check."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run the self-check")
    if parser.parse_args().test:
        self_test()
        return
    out = HERE / "aoi-grid.json"
    out.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
