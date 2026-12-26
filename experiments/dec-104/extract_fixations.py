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

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/dataset"))
from peitek import SCREEN_HEIGHT, SCREEN_WIDTH, aoi_letter, read_window, screen_position, to_image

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
