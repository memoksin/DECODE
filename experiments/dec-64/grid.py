"""DEC-64: split a code image into a 3x3 AOI grid (cells A-I) and write the cell coordinates.

  grid.py snippet.png                  writes snippet_grid.csv and snippet_grid.png next to the image
  grid.py snippet.png --out out_dir    writes them to out_dir instead
  grid.py snippet.png --grid 4         4x4 cells (A-P) instead of 3x3; files are named snippet_grid4x4.csv (DEC-110)
  grid.py --test                       self-check (stdlib only, no files kept)

Cells are named row by row: A B C / D E F / G H I.
CSV columns: cell, x1, y1, x2, y2 (pixels of the code image, origin top-left).
x1, y1 are inclusive and x2, y2 are exclusive: the cells tile the whole image with no gap and no overlap.
Cell edges are rounded to the nearest pixel, so cell sizes differ by at most 1 px.
The image size is the only input. The grid is in image pixels, not screen pixels:
fixation coordinates must be mapped into the image first (DEC-87 checks which system the dataset uses).
"""

import argparse
import csv
import sys
import tempfile
from pathlib import Path

N = 3
NAMES = "ABCDEFGHIJKLMNOP"  # enough for the largest grid (4x4)
GRID_SIZES = (2, 3, 4)
LINE_COLOR = (220, 20, 60)
LABEL_COLOR = (220, 20, 60)


def edges(size: int, n: int = N) -> list[int]:
    """n+1 edge positions from 0 to size, rounded to whole pixels."""
    return [round(i * size / n) for i in range(n + 1)]


def cells(width: int, height: int, grid: int = N) -> list[tuple[str, int, int, int, int]]:
    """(name, x1, y1, x2, y2) for the grid x grid cells, row by row."""
    xs, ys = edges(width, grid), edges(height, grid)
    out = []
    for r in range(grid):
        for c in range(grid):
            out.append((NAMES[r * grid + c], xs[c], ys[r], xs[c + 1], ys[r + 1]))
    return out


def write_csv(path: Path, rows: list[tuple[str, int, int, int, int]]) -> None:
    """Write the cell table as CSV: cell, x1, y1, x2, y2."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cell", "x1", "y1", "x2", "y2"])
        w.writerows(rows)


def draw_overlay(img, rows: list[tuple[str, int, int, int, int]]):
    """Copy of the image with the cell borders and names drawn on it."""
    # Pillow is imported where it is used, so that --test runs without it (CI has no Pillow).
    from PIL import ImageDraw

    out = img.convert("RGB")
    d = ImageDraw.Draw(out)
    for name, x1, y1, x2, y2 in rows:
        d.rectangle([x1, y1, x2 - 1, y2 - 1], outline=LINE_COLOR, width=2)
        d.text((x1 + 6, y1 + 4), name, fill=LABEL_COLOR)
    return out


def run(image_path: Path, out_dir: Path, grid: int = N) -> tuple[Path, Path]:
    """Split one image into the grid, write <stem>_grid.csv and <stem>_grid.png, return their paths.

    Other grid sizes get the size in the name (<stem>_grid4x4.csv) so the 3x3 files keep their names.
    """
    from PIL import Image

    img = Image.open(image_path)
    rows = cells(*img.size, grid)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = image_path.stem
    suffix = "grid" if grid == N else f"grid{grid}x{grid}"
    csv_path = out_dir / f"{stem}_{suffix}.csv"
    png_path = out_dir / f"{stem}_{suffix}.png"
    write_csv(csv_path, rows)
    draw_overlay(img, rows).save(png_path)
    print(f"{image_path.name}: {img.size[0]}x{img.size[1]} px")
    for name, x1, y1, x2, y2 in rows:
        print(f"  {name}: x {x1}-{x2}, y {y1}-{y2}")
    print(f"wrote {csv_path} and {png_path}")
    return csv_path, png_path


def self_test() -> int:
    """Check the grid math and the CSV output in a temp folder."""
    # edges tile the range exactly
    assert edges(99) == [0, 33, 66, 99]
    assert edges(100) == [0, 33, 67, 100]
    # 9 cells, names A-I, no gap, no overlap, whole image covered
    for w, h in [(99, 99), (100, 101), (1280, 720), (7, 5)]:
        rows = cells(w, h)
        assert [r[0] for r in rows] == list(NAMES[: N * N])
        area = sum((x2 - x1) * (y2 - y1) for _, x1, y1, x2, y2 in rows)
        assert area == w * h, (w, h, area)
        assert rows[0][1:3] == (0, 0) and rows[-1][3:5] == (w, h)
        for r in range(N):  # neighbours share an edge
            for c in range(N - 1):
                assert rows[r * N + c][3] == rows[r * N + c + 1][1]
        for r in range(N - 1):
            for c in range(N):
                assert rows[r * N + c][4] == rows[(r + 1) * N + c][2]
    # other grid sizes (DEC-110): 2x2 has 4 cells, 4x4 has 16, both tile the image
    for grid in (2, 4):
        rows = cells(747, 435, grid)
        assert [r[0] for r in rows] == list(NAMES[: grid * grid])
        assert sum((x2 - x1) * (y2 - y1) for _, x1, y1, x2, y2 in rows) == 747 * 435
        assert rows[-1][3:5] == (747, 435)
    assert cells(100, 60) == cells(100, 60, 3)
    # CSV round trip
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "t_grid.csv"
        write_csv(csv_path, cells(100, 60))
        lines = csv_path.read_text(encoding="utf-8").splitlines()
        assert lines[0] == "cell,x1,y1,x2,y2" and len(lines) == 10
        assert lines[1] == "A,0,0,33,20" and lines[-1] == "I,67,40,100,60", lines
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", nargs="?", type=Path)
    ap.add_argument("--out", type=Path, help="output folder (default: next to the image)")
    ap.add_argument("--grid", type=int, default=N, choices=GRID_SIZES, help="cells per side (default: 3)")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test:
        return self_test()
    if args.image is None:
        ap.error("image path required (or --test)")
    run(args.image, args.out or args.image.parent, args.grid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
