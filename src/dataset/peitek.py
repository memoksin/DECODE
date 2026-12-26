"""Read Peitek eye-tracker samples and extract I-DT fixations on the displayed code."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
from idt import idt

SCREEN_WIDTH, SCREEN_HEIGHT = 1920.0, 1080.0
TIME_COLUMN = 8
# eye -> (validity column, position column) in experiment_data.csv
EYE_COLUMNS = {"L": (1, 6), "R": (2, 7)}
AOI_LETTERS = "ABCDEFGHI"

MISSING_X, MISSING_Y = -SCREEN_WIDTH, -SCREEN_HEIGHT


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
    return MISSING_X, MISSING_Y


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


SCREEN_CM = (55.0, 32.5)  # Peitek et al. (2022) screen, as set by the dataset authors
DISTANCE_CM = 65.0
MIN_DURATION_MS = 100.0  # same as DEC-84


def pixels_to_degrees(points: np.ndarray) -> np.ndarray:
    """Screen pixels (x, y) to yaw and pitch in degrees, measured from the screen centre."""
    centre_x = SCREEN_WIDTH / 2
    centre_y = SCREEN_HEIGHT / 2
    centimetres_x = (points[:, 0] - centre_x) * SCREEN_CM[0] / SCREEN_WIDTH
    centimetres_y = (points[:, 1] - centre_y) * SCREEN_CM[1] / SCREEN_HEIGHT
    yaw = np.degrees(np.arctan(centimetres_x / DISTANCE_CM))
    pitch = np.degrees(np.arctan(centimetres_y / DISTANCE_CM))
    return np.stack([yaw, pitch], axis=1)


def average_eyes(window: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Mean of the two eyes (or the one valid eye) per sample; samples with no valid eye are dropped.

    Returns:
        Sample times in ms and screen positions in pixels.
    """
    missing = MISSING_X
    left = np.stack([window["L_X"], window["L_Y"]], axis=1)
    right = np.stack([window["R_X"], window["R_Y"]], axis=1)
    left_ok = window["L_X"] > missing
    right_ok = window["R_X"] > missing
    one_eye = np.where(left_ok[:, None], left, right)
    points = np.where((left_ok & right_ok)[:, None], (left + right) / 2, one_eye)
    valid = left_ok | right_ok
    return window["time"][valid], points[valid]


def idt_fixations(window: dict[str, np.ndarray], dispersion_deg: float, size: tuple[int, int]) -> list[dict]:
    """Return I-DT fixations in code image coordinates."""
    times, points = average_eyes(window)
    spans = idt(times, pixels_to_degrees(points), dispersion_deg, MIN_DURATION_MS)
    found = []
    for first, last in spans:
        centre = points[first : last + 1].mean(axis=0)
        x, y = to_image(centre[0], centre[1], *size)
        aoi = aoi_letter(x, y, *size)
        found.append({"start_ms": times[first], "duration_ms": times[last] - times[first], "x": x, "y": y, "aoi": aoi})
    return found
