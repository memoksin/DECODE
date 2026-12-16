"""DEC-104: fixations on one code snippet from a Peitek et al. (2022) eye-tracking file.

  extract_fixations.py <experiment_data.csv> --start S --end S --size W H --out fixations.csv
  extract_fixations.py --test                        self-check (numpy only, no I2MC needed)

--start and --end are seconds since the first gaze sample: the time the code was on screen.
--size is the code image in pixels, shown 1:1 in the middle of a 1920x1080 screen.
Fixations are found with I2MC (pip install I2MC) and the dataset authors' settings
(brains-on-code/NoviceVsExpert, Preprocessing05_PAPER_I2MC_fixxation_detection.ipynb).
"""

import argparse
import sys
from pathlib import Path

import numpy as np

SCREEN_WIDTH, SCREEN_HEIGHT = 1920.0, 1080.0
TIME_COLUMN = 8
# eye -> (validity column, position column) in experiment_data.csv
EYE_COLUMNS = {"L": (1, 6), "R": (2, 7)}
AOI_LETTERS = "ABCDEFGHI"

I2MC_OPTIONS = {
    "xres": SCREEN_WIDTH,
    "yres": SCREEN_HEIGHT,
    "missingx": -SCREEN_WIDTH,
    "missingy": -SCREEN_HEIGHT,
    "freq": 250.0,
    "scrSz": [55.0, 32.5],
    "disttoscreen": 65.0,
    "windowtimeInterp": 0.1,
    "edgeSampInterp": 2,
    "maxdisp": SCREEN_WIDTH * 0.2 * np.sqrt(2),
    "windowtime": 0.2,
    "steptime": 0.02,
    "maxerrors": 100,
    "downsamples": [2, 5, 10],
    "downsampFilter": False,
    "cutoffstd": 2.0,
    "onoffsetThresh": 3.0,
    "maxMergeDist": 40.0,
    "maxMergeTime": 60.0,
    "minFixDur": 90.0,
}


def screen_position(cell: str, valid: str) -> tuple[float, float]:
    """One eye's position in screen pixels, or the I2MC missing value.

    Args:
        cell: "(x, y)" normalised to the screen, as written by the eye tracker.
        valid: the eye's validity flag, "1" when usable.
    """
    x, y = (float(value) for value in cell.strip("()").split(","))
    x, y = x * SCREEN_WIDTH, y * SCREEN_HEIGHT
    # comparisons with nan are false, so a nan position counts as missing
    usable = valid == "1" and -SCREEN_WIDTH <= x <= 2 * SCREEN_WIDTH
    if usable and -SCREEN_HEIGHT <= y <= 2 * SCREEN_HEIGHT:
        return x, y
    return I2MC_OPTIONS["missingx"], I2MC_OPTIONS["missingy"]


def read_window(gaze_path: Path, start: float, end: float) -> dict[str, np.ndarray]:
    """Read the samples between start and end seconds in the layout I2MC expects."""
    columns = {name: [] for name in ("time", "L_X", "L_Y", "R_X", "R_Y", "LValidity", "RValidity")}
    first_stamp = None
    with gaze_path.open(encoding="utf-8") as source:
        for line in source:
            parts = line.rstrip("\n").split(";")
            stamp = int(parts[TIME_COLUMN])
            if first_stamp is None:
                first_stamp = stamp
            seconds = (stamp - first_stamp) / 1e6
            if not start <= seconds < end:
                continue
            columns["time"].append((seconds - start) * 1000)
            for eye, (valid_column, position_column) in EYE_COLUMNS.items():
                x, y = screen_position(parts[position_column], parts[valid_column])
                columns[f"{eye}_X"].append(x)
                columns[f"{eye}_Y"].append(y)
                columns[f"{eye}Validity"].append(int(parts[valid_column]))
    return {name: np.array(values) for name, values in columns.items()}


def to_image(x: float, y: float, width: int, height: int) -> tuple[float, float]:
    """Screen pixels to pixels of a centred code image."""
    return x - (SCREEN_WIDTH - width) / 2, y - (SCREEN_HEIGHT - height) / 2


def aoi_letter(x: float, y: float, width: int, height: int) -> str:
    """3x3 grid cell (A-I, row by row) of an image position, "-" when outside."""
    if not (0 <= x < width and 0 <= y < height):
        return "-"
    return AOI_LETTERS[int(y // (height / 3)) * 3 + int(x // (width / 3))]


def extract(gaze_path: Path, start: float, end: float, width: int, height: int) -> list[dict]:
    """Run I2MC on the window and place every fixation on the code image."""
    # imported here so the self-check runs without I2MC
    import I2MC

    data = read_window(gaze_path, start, end)
    # I2MC starts its 2-means clustering at random points; a fixed seed makes runs repeatable
    np.random.seed(0)
    # I2MC changes the options it is given
    found = I2MC.I2MC(data, dict(I2MC_OPTIONS), logging=False)[0]
    fixations = []
    for onset, duration, screen_x, screen_y in zip(
        found["startT"], found["dur"], found["xpos"], found["ypos"], strict=True
    ):
        x, y = to_image(screen_x, screen_y, width, height)
        aoi = aoi_letter(x, y, width, height)
        fixations.append({"start_ms": onset, "duration_ms": duration, "x": x, "y": y, "aoi": aoi})
    return fixations


def self_test() -> int:
    """Check the coordinate conversion and the grid."""
    assert screen_position("(0.5, 0.5)", "1") == (960.0, 540.0)
    assert screen_position("(0.5, 0.5)", "0") == (-1920.0, -1080.0)
    assert screen_position("(nan, nan)", "1") == (-1920.0, -1080.0)
    assert to_image(960, 540, 747, 435) == (373.5, 217.5)
    assert aoi_letter(0, 0, 300, 300) == "A"
    assert aoi_letter(299, 299, 300, 300) == "I"
    assert aoi_letter(150, 100, 300, 300) == "E"
    assert aoi_letter(300, 0, 300, 300) == "-"
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gaze", nargs="?", type=Path, help="experiment_data.csv of one Developer")
    parser.add_argument("--start", type=float, help="code onset, seconds since the first sample")
    parser.add_argument("--end", type=float, help="code offset, seconds since the first sample")
    parser.add_argument("--size", type=int, nargs=2, metavar=("W", "H"), help="code image pixels")
    parser.add_argument("--out", type=Path, help="CSV to write")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if None in (args.gaze, args.start, args.end, args.size, args.out):
        parser.error("a gaze file, --start, --end, --size and --out are required (or --test)")
    fixations = extract(args.gaze, args.start, args.end, *args.size)
    lines = ["index,start_ms,duration_ms,x,y,aoi"]
    for index, fixation in enumerate(fixations, 1):
        lines.append(
            f"{index},{fixation['start_ms']:.0f},{fixation['duration_ms']:.0f},"
            f"{fixation['x']:.0f},{fixation['y']:.0f},{fixation['aoi']}"
        )
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(fixations)} fixations")
    print("".join(fixation["aoi"] for fixation in fixations))
    return 0


if __name__ == "__main__":
    sys.exit(main())
