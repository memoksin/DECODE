"""DEC-104: compare I-DT (DEC-84 code) with I2MC on one Developer and one code snippet.

  compare_fixation_methods.py <experiment_data.csv> --start S --end S --size W H
                              [--figure out.png --code-image code.png]
  compare_fixation_methods.py --test                 self-check (numpy only)

Both methods run on the same gaze window (see extract_fixations.py for the arguments).
The table shows, for I-DT at several dispersion thresholds, how close it is to I2MC:
  - shared fixation time: time both call a fixation / time either calls a fixation
  - AOI sequence similarity: DEC-68 formula, after merging repeated letters.
The figure puts the fixations of both methods on the code image and plots shared time
against the I-DT threshold.
"""

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np

EXPERIMENTS = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(EXPERIMENTS / "dec-68")]

import extract_fixations
from compare import edit_distance

SCREEN_CM = (55.0, 32.5)  # Peitek et al. (2022) screen, as set by the dataset authors
DISTANCE_CM = 65.0
MIN_DURATION_MS = 100.0  # same as DEC-84
THRESHOLDS_DEG = (4.0, 3.0, 2.5, 2.0, 1.5, 1.0)
PANEL_THRESHOLD_DEG = 3.0  # DEC-84 default; drawn next to I2MC
SAMPLE_STEP_MS = 4.0  # 250 Hz tracker
NUMBERED_FIXATIONS = 25


def pixels_to_degrees(points: np.ndarray) -> np.ndarray:
    """Screen pixels (x, y) to yaw and pitch in degrees, measured from the screen centre."""
    centre_x = extract_fixations.SCREEN_WIDTH / 2
    centre_y = extract_fixations.SCREEN_HEIGHT / 2
    centimetres_x = (points[:, 0] - centre_x) * SCREEN_CM[0] / extract_fixations.SCREEN_WIDTH
    centimetres_y = (points[:, 1] - centre_y) * SCREEN_CM[1] / extract_fixations.SCREEN_HEIGHT
    yaw = np.degrees(np.arctan(centimetres_x / DISTANCE_CM))
    pitch = np.degrees(np.arctan(centimetres_y / DISTANCE_CM))
    return np.stack([yaw, pitch], axis=1)


def average_eyes(window: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Mean of the two eyes (or the one valid eye) per sample; samples with no valid eye are dropped.

    Returns:
        Sample times in ms and screen positions in pixels.
    """
    missing = extract_fixations.I2MC_OPTIONS["missingx"]
    left = np.stack([window["L_X"], window["L_Y"]], axis=1)
    right = np.stack([window["R_X"], window["R_Y"]], axis=1)
    left_ok = window["L_X"] > missing
    right_ok = window["R_X"] > missing
    one_eye = np.where(left_ok[:, None], left, right)
    points = np.where((left_ok & right_ok)[:, None], (left + right) / 2, one_eye)
    valid = left_ok | right_ok
    return window["time"][valid], points[valid]


def idt_fixations(window: dict[str, np.ndarray], dispersion_deg: float, size: tuple[int, int]) -> list[dict]:
    """Fixations of DEC-84's I-DT on the same window, in the format of extract_fixations."""
    # DEC-84 imports the DEC-39 helpers, so its folders are only added when this runs
    sys.path[:0] = [str(EXPERIMENTS / "dec-84"), str(EXPERIMENTS / "dec-39")]
    import fixations as dec84

    times, points = average_eyes(window)
    spans = dec84.idt(times, pixels_to_degrees(points), dispersion_deg, MIN_DURATION_MS)
    found = []
    for first, last in spans:
        centre = points[first : last + 1].mean(axis=0)
        x, y = extract_fixations.to_image(centre[0], centre[1], *size)
        aoi = extract_fixations.aoi_letter(x, y, *size)
        found.append({"start_ms": times[first], "duration_ms": times[last] - times[first], "x": x, "y": y, "aoi": aoi})
    return found


def merge_repeats(sequence: str) -> str:
    """Collapse runs of the same AOI letter: "AABBA" -> "ABA"."""
    return "".join(letter for letter, _ in itertools.groupby(sequence))


def similarity_percent(first: str, second: str) -> float:
    """DEC-68 similarity: 100 * (1 - edit distance / length of the longer sequence)."""
    longest = max(len(first), len(second))
    if longest == 0:
        return 100.0
    return 100 * (1 - edit_distance(first, second) / longest)


def sequence_of(fixations: list[dict]) -> str:
    """AOI letters of the fixations in order."""
    return "".join(fixation["aoi"] for fixation in fixations)


def fixation_mask(fixations: list[dict], grid_ms: np.ndarray) -> np.ndarray:
    """True on every grid time that lies inside a fixation."""
    mask = np.zeros(len(grid_ms), dtype=bool)
    for fixation in fixations:
        start = fixation["start_ms"]
        mask |= (grid_ms >= start) & (grid_ms <= start + fixation["duration_ms"])
    return mask


def shared_time_ratio(first_mask: np.ndarray, second_mask: np.ndarray) -> float:
    """Time in a fixation under both methods / time in a fixation under either."""
    either = np.count_nonzero(first_mask | second_mask)
    if either == 0:
        return 0.0
    return np.count_nonzero(first_mask & second_mask) / either


def describe(name: str, fixations: list[dict], reference: list[dict], grid_ms: np.ndarray) -> dict:
    """One table row: counts, durations and closeness to the reference (I2MC)."""
    durations = [fixation["duration_ms"] for fixation in fixations]
    mask = fixation_mask(fixations, grid_ms)
    reference_sequence = sequence_of(reference)
    sequence = sequence_of(fixations)
    return {
        "name": name,
        "count": len(fixations),
        "median_ms": float(np.median(durations)) if durations else 0.0,
        "in_fixation": float(mask.mean()),
        "shared": shared_time_ratio(mask, fixation_mask(reference, grid_ms)),
        "similarity": similarity_percent(merge_repeats(sequence), merge_repeats(reference_sequence)),
        "similarity_raw": similarity_percent(sequence, reference_sequence),
    }


def markdown_table(rows: list[dict]) -> str:
    """Rows from describe() as a Markdown table (the first row is the reference)."""
    lines = [
        "| Method | Fixations | Median ms | Time in fixation | Shared fixation time | AOI similarity (merged) | AOI similarity (raw) |",
        "|---|---|---|---|---|---|---|",
    ]
    for index, row in enumerate(rows):
        reference = index == 0
        shared = "-" if reference else f"{row['shared']:.1%}"
        similarity = "-" if reference else f"{row['similarity']:.1f}"
        raw = "-" if reference else f"{row['similarity_raw']:.1f}"
        lines.append(
            f"| {row['name']} | {row['count']} | {row['median_ms']:.0f} | {row['in_fixation']:.1%} "
            f"| {shared} | {similarity} | {raw} |"
        )
    return "\n".join(lines)


def draw_panel(code_image, fixations: list[dict], title: str, scale: float):
    """Code image with the fixations on it: circles sized by duration, numbered at the start."""
    from PIL import Image, ImageDraw

    width, height = code_image.size
    panel = code_image.convert("RGBA").resize((int(width * scale), int(height * scale)))
    overlay = Image.new("RGBA", panel.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for number in (1, 2):
        draw.line((number * panel.width / 3, 0, number * panel.width / 3, panel.height), fill=(120, 120, 120, 150))
        draw.line((0, number * panel.height / 3, panel.width, number * panel.height / 3), fill=(120, 120, 120, 150))
    points = [(fixation["x"] * scale, fixation["y"] * scale) for fixation in fixations]
    for before, after in itertools.pairwise(points[:NUMBERED_FIXATIONS]):
        draw.line((*before, *after), fill=(30, 90, 220, 140), width=2)
    for fixation, (x, y) in zip(fixations, points, strict=True):
        radius = 3 + min(fixation["duration_ms"] / 60, 12)
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius), fill=(255, 140, 0, 90), outline=(200, 80, 0, 200)
        )
    for number, (x, y) in enumerate(points[:NUMBERED_FIXATIONS], start=1):
        draw.text((x, y), str(number), fill=(0, 0, 0, 255), anchor="mm", font_size=13)
    labelled = Image.new("RGBA", (panel.width, panel.height + 34), (255, 255, 255, 255))
    labelled.paste(Image.alpha_composite(panel, overlay), (0, 34))
    ImageDraw.Draw(labelled).text((8, 6), title, fill=(0, 0, 0, 255), font_size=20)
    return labelled


def draw_threshold_chart(rows: list[dict], size: tuple[int, int]):
    """Bars of shared fixation time with I2MC for every I-DT threshold."""
    from PIL import Image, ImageDraw

    chart = Image.new("RGBA", size, (255, 255, 255, 255))
    draw = ImageDraw.Draw(chart)
    draw.text((8, 6), "Shared fixation time with I2MC, by I-DT dispersion threshold", fill=(0, 0, 0, 255), font_size=20)
    left, top, bar_height = 150, 50, 34
    for index, row in enumerate(rows[1:]):
        y = top + index * (bar_height + 10)
        draw.text((8, y + 6), row["name"], fill=(0, 0, 0, 255), font_size=18)
        length = int((size[0] - left - 90) * row["shared"])
        draw.rectangle((left, y, left + length, y + bar_height), fill=(60, 120, 200, 255))
        draw.text((left + length + 8, y + 6), f"{row['shared']:.0%}", fill=(0, 0, 0, 255), font_size=18)
    return chart


def save_figure(path: Path, code_image_path: Path, rows: list[dict], panels: list[tuple[str, list[dict]]]) -> None:
    """Both methods on the code image side by side, the threshold chart underneath."""
    from PIL import Image

    code_image = Image.open(code_image_path)
    scale = 1.5
    drawn = [draw_panel(code_image, fixations, title, scale) for title, fixations in panels]
    total_width = sum(panel.width for panel in drawn)
    chart = draw_threshold_chart(rows, (total_width, 60 + 44 * (len(rows) - 1)))
    canvas = Image.new("RGBA", (total_width, drawn[0].height + chart.height), (255, 255, 255, 255))
    offset = 0
    for panel in drawn:
        canvas.paste(panel, (offset, 0))
        offset += panel.width
    canvas.paste(chart, (0, drawn[0].height))
    canvas.convert("RGB").save(path)


def compare(
    gaze_path: Path, start: float, end: float, size: tuple[int, int]
) -> tuple[list[dict], list[tuple[str, list[dict]]]]:
    """Run I2MC and I-DT on the window; return the table rows and the two fixation lists to draw."""
    window = extract_fixations.read_window(gaze_path, start, end)
    i2mc = extract_fixations.extract(gaze_path, start, end, *size)
    grid_ms = np.arange(0, (end - start) * 1000, SAMPLE_STEP_MS)
    rows = [describe("I2MC (dataset authors)", i2mc, i2mc, grid_ms)]
    panel_fixations = []
    for threshold in THRESHOLDS_DEG:
        fixations = idt_fixations(window, threshold, size)
        rows.append(describe(f"I-DT {threshold:.1f} deg", fixations, i2mc, grid_ms))
        if threshold == PANEL_THRESHOLD_DEG:
            panel_fixations = fixations
    return rows, [("I2MC", i2mc), (f"I-DT {PANEL_THRESHOLD_DEG:.1f} deg", panel_fixations)]


def self_test() -> int:
    """Check the conversions and the measures on small made-up inputs."""
    centre = pixels_to_degrees(np.array([[960.0, 540.0]]))
    assert np.allclose(centre, [[0.0, 0.0]])
    right_edge = pixels_to_degrees(np.array([[1920.0, 540.0]]))[0, 0]
    assert abs(right_edge - np.degrees(np.arctan(27.5 / 65.0))) < 1e-9

    missing = extract_fixations.I2MC_OPTIONS["missingx"]
    window = {
        "time": np.array([0.0, 4.0, 8.0]),
        "L_X": np.array([100.0, missing, missing]),
        "L_Y": np.array([200.0, missing, missing]),
        "R_X": np.array([300.0, 500.0, missing]),
        "R_Y": np.array([400.0, 600.0, missing]),
    }
    times, points = average_eyes(window)
    assert list(times) == [0.0, 4.0]
    assert points.tolist() == [[200.0, 300.0], [500.0, 600.0]]

    assert merge_repeats("AABBBA") == "ABA"
    assert similarity_percent("ABC", "ABC") == 100.0
    assert similarity_percent("ABC", "ABD") == 100 * (1 - 1 / 3)
    assert similarity_percent("", "") == 100.0

    grid_ms = np.arange(0, 100, 4.0)
    first = fixation_mask([{"start_ms": 0.0, "duration_ms": 40.0}], grid_ms)
    second = fixation_mask([{"start_ms": 20.0, "duration_ms": 40.0}], grid_ms)
    assert shared_time_ratio(first, first) == 1.0
    assert shared_time_ratio(first, np.zeros_like(first)) == 0.0
    # first covers 0-40 ms, second 20-60 ms: 20-40 shared out of 0-60 either (6 of 16 grid steps)
    assert abs(shared_time_ratio(first, second) - 6 / 16) < 1e-9
    print("self-test ok")
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gaze", nargs="?", type=Path, help="experiment_data.csv of one Developer")
    parser.add_argument("--start", type=float, help="code onset, seconds since the first sample")
    parser.add_argument("--end", type=float, help="code offset, seconds since the first sample")
    parser.add_argument("--size", type=int, nargs=2, metavar=("W", "H"), help="code image pixels")
    parser.add_argument("--figure", type=Path, help="PNG to write (needs --code-image)")
    parser.add_argument("--code-image", type=Path, help="the code snippet image")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if None in (args.gaze, args.start, args.end, args.size):
        parser.error("a gaze file, --start, --end and --size are required (or --test)")
    if args.figure and not args.code_image:
        parser.error("--figure needs --code-image")
    rows, panels = compare(args.gaze, args.start, args.end, tuple(args.size))
    print(markdown_table(rows))
    if args.figure:
        save_figure(args.figure, args.code_image, rows, panels)
        print(f"figure: {args.figure}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
