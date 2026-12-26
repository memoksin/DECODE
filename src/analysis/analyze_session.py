"""DEC-70: one recorded session -> gaze -> fixations -> AOI sequence -> classification report.

  analyze_session.py rec/X.webm                 full analysis; X.json (the events) must sit next to it
  analyze_session.py rec/X.webm --reuse         skip the gaze model, use the cached X-gaze.csv
  analyze_session.py --test                     self-check (numpy only, no models)

Input is the recording of the DEC-116 screens, made inside MiroTalk (docs/dec-70-mirotalk-entegrasyon.md).
Each step is the existing one: gaze and fixations DEC-84, screen mapping DEC-39, 3x3 cells DEC-66,
trending paths and string matching DEC-68, report page DEC-85. This file only connects them.
Output next to the video: X-gaze.csv, X-fixations.csv, X-result.json, X-report.html.

Run from src/analysis with the L2CS weights (see src/README.md):
  uv run --python 3.12 python analyze_session.py rec/X.webm
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STA = HERE.parent / "sta"
sys.path.insert(0, str(STA))

import idt
from calibration import fit, px_to_deg
from code_grid import image_cell
from predict import predict

REPORT_PAGE = HERE / "report.html"
REPORT_DATA_TAG = '<script type="application/json" id="embedded-results">'
CELL_NAMES = "ABCDEFGHI"
DISCARD_MS = 500  # the eyes still travel to a new dot; same value as the DEC-39 pilot
MIN_DOTS = 6  # fewer calibration dots with a face: no fit (DEC-39)
CALIBRATION_LIMIT_DEG = 2.0  # placeholder: the team has not decided it yet (DEC-69)

# Snippets of the code screen: size in the dataset's own pixels, and the trending paths of that code.
SNIPPETS = {
    "LengthOfLast": {"size": (747, 435), "paths": STA / "trending_paths_code_a.json"},
    "InsertSort": {"size": (615, 385), "paths": STA / "trending_paths_code_b.json"},
}


# ---------- what was on the screen, and when ----------


def times_of(events, event_type):
    """Times (ms) of every event of one type."""
    return [event["t_ms"] for event in events if event["type"] == event_type]


def latest(events, event_type, time_ms):
    """Last event of one type at or before a time, or None."""
    found = [event for event in events if event["type"] == event_type and event["t_ms"] <= time_ms]
    return found[-1] if found else None


def reading_window(events):
    """(start, end) of the code reading in ms.

    Raises:
        ValueError: the code was not shown, or reading has no end.
    """
    starts, ends = times_of(events, "code_start"), times_of(events, "code_end")
    if not starts or not ends or ends[-1] <= starts[0]:
        raise ValueError("the recording has no finished code reading")
    return starts[0], ends[-1]


def dot_windows(events):
    """Dots of the last calibration try and of both validation rounds, with the time they can be used.

    Returns:
        [{group, x_px, y_px, from_ms, to_ms}]; group is "calibration", "before_reading" or "after_reading".
    """
    runs = times_of(events, "calibration_start")
    last_run = runs[-1] if runs else 0.0
    dots, shown = [], None
    for event in events:
        if event["t_ms"] < last_run:
            continue  # an earlier try, replaced by a newer one
        if event["type"] == "dot_start":
            shown = event
        elif event["type"] == "dot_end" and shown is not None:
            dots.append(
                {
                    "group": shown.get("round", "before_reading") if shown["set"] == "validation" else "calibration",
                    "x_px": shown["x_px"],
                    "y_px": shown["y_px"],
                    "from_ms": shown["t_ms"] + DISCARD_MS,
                    "to_ms": event["t_ms"],
                }
            )
            shown = None
    return dots


def window_at(events, time_ms):
    """(width, height) of the page in CSS px at a time."""
    size = latest(events, "window_size", time_ms)
    if size is None:
        raise ValueError("the recording has no window size")
    return size["width"], size["height"]


# ---------- calibration ----------


def samples_in(rows, start_ms, end_ms):
    """Gaze angles (n, 2) of the frames with a face between two times."""
    angles = [
        [float(row["yaw"]), float(row["pitch"])]
        for row in rows
        if start_ms <= float(row["t_ms"]) < end_ms and row["yaw"] not in ("", None)
    ]
    return np.array(angles).reshape(-1, 2)


def fit_screen(rows, dots, window):
    """Fit gaze angles -> percent of the page on the calibration dots (DEC-39 ridge regression).

    Raises:
        ValueError: too few dots have frames with a face.
    """
    angles, targets, used_dots = [], [], 0
    for dot in dots:
        samples = samples_in(rows, dot["from_ms"], dot["to_ms"])
        if dot["group"] != "calibration" or not len(samples):
            continue
        used_dots += 1
        angles.append(samples)
        targets.append(np.tile([100 * dot["x_px"] / window[0], 100 * dot["y_px"] / window[1]], (len(samples), 1)))
    if used_dots < MIN_DOTS:
        raise ValueError(f"the face was visible on only {used_dots} calibration dots, {MIN_DOTS} are needed")
    return fit(np.concatenate(angles), np.concatenate(targets))


def validation_error(rows, dots, group, to_percent, geometry):
    """Mean error of one validation round in degrees, or None when a dot has no frame with a face.

    Each dot counts once: the median of its frames is compared with the place of the dot.

    Args:
        rows: gaze rows.
        dots: result of dot_windows().
        group: "before_reading" or "after_reading".
        to_percent: result of fit_screen().
        geometry: {window, px_per_cm, distance_cm}.
    """
    predicted, targets = [], []
    window = np.array(geometry["window"], float)
    for dot in dots:
        if dot["group"] != group:
            continue
        samples = samples_in(rows, dot["from_ms"], dot["to_ms"])
        if not len(samples):
            return None
        predicted.append(np.median(to_percent(samples), axis=0) / 100 * window)
        targets.append([dot["x_px"], dot["y_px"]])
    if not targets:
        return None
    errors = px_to_deg(
        np.array(predicted), np.array(targets), geometry["px_per_cm"], geometry["distance_cm"], window / 2
    )
    return round(float(errors.mean()), 2)


# ---------- reading ----------


def layout_at(events, time_ms):
    """Code panel (left, top, right, bottom) in percent of the page at a time, and the snippet name."""
    layout = latest(events, "code_layout", time_ms) or next(event for event in events if event["type"] == "code_layout")
    panel, page = layout["panel"], layout["viewport"]
    bounds = (
        100 * panel["left"] / page["width"],
        100 * panel["top"] / page["height"],
        100 * (panel["left"] + panel["width"]) / page["width"],
        100 * (panel["top"] + panel["height"]) / page["height"],
    )
    return bounds, layout["snippet"]


def cells_of(found, events, image_size):
    """Add the 3x3 cell name to each fixation ("" outside the code) and return the AOI sequence."""
    for fixation in found:
        panel, _ = layout_at(events, fixation["start_ms"])
        cell = image_cell(fixation["x_pct"], fixation["y_pct"], panel, image_size)
        fixation["cell"] = "" if cell is None else CELL_NAMES[cell]
    return "".join(fixation["cell"] for fixation in found)


def unreliable_reasons(errors, window_changed):
    """Plain sentences that say why a result is unreliable; empty when it is reliable."""
    reasons = []
    for error, when in ((errors["before_reading"], "before"), (errors["after_reading"], "after")):
        if error is None:
            reasons.append(f"The gaze error {when} reading could not be measured.")
        elif error > CALIBRATION_LIMIT_DEG:
            # two decimals: 2.04 must not read as "2.0°, above the 2.0° limit"
            reasons.append(
                f"The gaze error {when} reading is {error:.2f}°, above the {CALIBRATION_LIMIT_DEG:.1f}° limit."
            )
    if window_changed:
        reasons.append("The window size changed after calibration.")
    return reasons


def analyse(rows, recording, screen_inch, distance_cm):
    """Everything after the gaze model: calibration, fixations, AOI sequence, classification.

    Args:
        rows: gaze rows (t_ms, yaw, pitch) of the whole recording.
        recording: content of the events JSON.
        screen_inch: assumed screen diagonal; only used to turn the error into degrees.
        distance_cm: assumed distance to the screen; same use.

    Returns:
        (result dict, fixation list).
    """
    events = recording["events"]
    start_ms, end_ms = reading_window(events)
    dots = dot_windows(events)
    calibration_dots = [dot for dot in dots if dot["group"] == "calibration"]
    if not calibration_dots:
        raise ValueError("the recording has no calibration")
    window = window_at(events, calibration_dots[-1]["to_ms"])
    to_percent = fit_screen(rows, dots, window)

    screen = recording["screen"]
    if not screen.get("width") or not screen.get("height"):
        raise ValueError("the recording has no screen size")
    geometry = {
        "window": window,
        "px_per_cm": math.hypot(screen["width"], screen["height"]) / (screen_inch * 2.54),
        "distance_cm": distance_cm,
    }
    errors = {}
    for group in ("before_reading", "after_reading"):
        errors[group] = validation_error(rows, dots, group, to_percent, geometry)

    reading_rows = [row for row in rows if start_ms <= float(row["t_ms"]) <= end_ms]
    with_face = sum(row["yaw"] not in ("", None) for row in reading_rows)
    found = idt.fixations(reading_rows, to_screen=to_percent)
    snippet = layout_at(events, start_ms)[1]
    sequence = cells_of(found, events, SNIPPETS[snippet]["size"])

    prediction = None
    if sequence:
        paths = json.loads(SNIPPETS[snippet]["paths"].read_text(encoding="utf-8"))
        prediction = predict(sequence, paths)
    sizes = {(e["width"], e["height"]) for e in events if e["type"] == "window_size" and start_ms < e["t_ms"] <= end_ms}
    window_changed = window_at(events, start_ms) != window or bool(sizes - {window})
    reasons = unreliable_reasons(errors, window_changed)
    return {
        "snippet": snippet,
        "sequence": sequence,
        "prediction": prediction["prediction"] if prediction else None,
        "similarity_percent": prediction["similarity_percent"] if prediction else None,
        "reliable": not reasons,
        "unreliable_reasons": reasons,
        "gaze_error_deg": errors,
        "gaze_error_limit_deg": CALIBRATION_LIMIT_DEG,
        "assumed_screen_inch": screen_inch,
        "assumed_distance_cm": distance_cm,
        "reading_seconds": round((end_ms - start_ms) / 1000, 1),
        "reading_frames": len(reading_rows),
        "reading_frames_with_face": with_face,
        "fixations": len(found),
        "fixations_on_code": len(sequence),
    }, found


# ---------- report ----------


def report_data(result, recording):
    """The result in the shape that the DEC-85 report page reads."""
    errors = [error for error in result["gaze_error_deg"].values() if error is not None]
    similarity = result["similarity_percent"]
    developer = {
        "name": recording.get("developer", "Developer"),
        "predicted_class": result["prediction"],
        "similarity_pct": similarity,
        "calibration_error_deg": max(errors) if errors else None,
        "reliable": result["reliable"],
        "reasons": result["unreliable_reasons"],
    }
    session = {
        "name": recording.get("room", "Session"),
        "started_at": recording["started_at"][:16].replace("T", " ") + " UTC",
        "duration_min": round(recording["duration_ms"] / 60000, 1),
        "language": "Java",
        "developers": [developer],
    }
    return {"synthetic": False, "calibration_limit_deg": CALIBRATION_LIMIT_DEG, "sessions": [session]}


def report_html(data):
    """The DEC-85 report page with the data inside, so it opens without a server."""
    page = REPORT_PAGE.read_text(encoding="utf-8")
    if REPORT_DATA_TAG not in page:
        raise ValueError(f"{REPORT_PAGE.name} has no place for the data")
    # "<" would let a name such as "</script>" end the data block
    text = json.dumps(data).replace("<", "\\u003c")
    return page.replace(REPORT_DATA_TAG, REPORT_DATA_TAG + text, 1)


# ---------- self-check ----------


def synthetic_recording():
    """A session with known gaze: angles are a linear function of the place on a 1000 x 500 page."""
    events = [{"t_ms": 0.0, "type": "window_size", "width": 1000, "height": 500}]
    rows = []

    def look_at(x_px, y_px, start_ms, duration_ms):
        for time_ms in np.arange(start_ms, start_ms + duration_ms, 1000 / 30):
            rows.append({"t_ms": round(float(time_ms), 1), "yaw": (x_px - 500) / 25, "pitch": (250 - y_px) / 25})

    def show_dots(places, start_ms, **label):
        for x_share, y_share in places:
            place = {"x_px": 1000 * x_share, "y_px": 500 * y_share}
            events.append({"t_ms": start_ms, "type": "dot_start", **label, **place})
            look_at(place["x_px"], place["y_px"], start_ms, 1000)
            events.append({"t_ms": start_ms + 1000, "type": "dot_end"})
            start_ms += 1000

    grid = [(x, y) for y in (0.1, 0.5, 0.9) for x in (0.1, 0.5, 0.9)]
    checks = [(x, y) for y in (0.3, 0.7) for x in (0.3, 0.7)]
    events.append({"t_ms": 0.0, "type": "calibration_start"})
    show_dots(grid, 0.0, set="calibration")
    show_dots(checks, 9000.0, set="validation", round="before_reading")
    panel = {"left": 100, "top": 50, "width": 800, "height": 400}
    layout = {"snippet": "LengthOfLast", "panel": panel, "viewport": {"width": 1000, "height": 500}}
    events += [{"t_ms": 13000.0, "type": "code_layout", **layout}, {"t_ms": 13000.0, "type": "code_start"}]
    # cells A, E, I, then the white margin outside the code
    for index, (x_px, y_px) in enumerate([(200, 100), (500, 250), (800, 400), (30, 20)]):
        look_at(x_px, y_px, 13000 + 500 * index, 500)
    events.append({"t_ms": 15000.0, "type": "code_end"})
    show_dots(checks, 15000.0, set="validation", round="after_reading")
    recording = {
        "started_at": "2026-12-25T01:02:03.000Z",
        "duration_ms": 19000,
        "screen": {"width": 1000, "height": 500},
        "developer": "</script>",
        "events": events,
    }
    return rows, recording


def self_test():
    """Check the sequence, the error, the reliability rules and the report on a session with known gaze."""
    rows, recording = synthetic_recording()
    result, found = analyse(rows, recording, 15.6, 60)
    assert result["sequence"] == "AEI" and len(found) == 4, (result, found)
    assert result["gaze_error_deg"]["before_reading"] < 0.1 and result["reliable"], result
    assert result["prediction"] in ("novice", "experienced", "undecided")

    # the head moved during reading: the check after reading must catch it
    shifted = [dict(row, yaw=row["yaw"] + 8) if row["t_ms"] >= 15000 else row for row in rows]
    result, _ = analyse(shifted, recording, 15.6, 60)
    assert not result["reliable"] and "after reading" in result["unreliable_reasons"][0], result

    just_above = unreliable_reasons({"before_reading": CALIBRATION_LIMIT_DEG + 0.04, "after_reading": 0.0}, False)
    assert just_above == ["The gaze error before reading is 2.04°, above the 2.0° limit."], just_above

    # an older, bad calibration try must not be used
    old_try = [
        {"t_ms": -2000.0, "type": "calibration_start"},
        {"t_ms": -2000.0, "type": "dot_start", "set": "calibration", "x_px": 1, "y_px": 1},
        {"t_ms": -1000.0, "type": "dot_end"},
    ]
    assert len(dot_windows(old_try + recording["events"])) == 17

    no_face = [dict(row, yaw="", pitch="") for row in rows]
    for bad_rows, bad_recording in ((no_face, recording), (rows, dict(recording, events=recording["events"][:5]))):
        try:
            analyse(bad_rows, bad_recording, 15.6, 60)
        except ValueError:
            continue
        raise AssertionError("a recording without calibration or reading must be refused")

    page = report_html(report_data(result, recording))
    assert "\\u003c/script>" in page and '"synthetic": false' in page
    print("ok")


def parse_args():
    """Command line arguments; see the module docstring for usage."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--reuse", action="store_true", help="use the cached gaze CSV")
    parser.add_argument("--step", type=int, default=1, help="use every Nth frame (the gaze model is slow on CPU)")
    parser.add_argument("--screen-inch", type=float, default=15.6, help="assumed screen diagonal")
    parser.add_argument("--distance-cm", type=float, default=60, help="assumed distance to the screen")
    parser.add_argument("--test", action="store_true", help="run the self-check")
    args = parser.parse_args()
    if not args.test and not args.video:
        parser.error("video path required")
    if args.step < 1:
        parser.error("--step must be >= 1")
    return args


def main():
    """Command line entry: writes the gaze, the fixations, the result and the report next to the video."""
    args = parse_args()
    if args.test:
        self_test()
        return
    video = args.video.resolve()
    recording = json.loads(video.with_suffix(".json").read_text(encoding="utf-8"))
    windows = [(dot["from_ms"], dot["to_ms"]) for dot in dot_windows(recording["events"])]
    windows.append(reading_window(recording["events"]))

    def is_needed(time_ms):
        return any(start <= time_ms <= end for start, end in windows)

    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if args.reuse:
        rows, info = idt.read_gaze_csv(gaze_csv), {}
    else:
        rows, info = idt.gaze_of(video, keep=is_needed, step=args.step)
        idt.write_csv(gaze_csv, rows, ["t_ms", "yaw", "pitch"])
    result, found = analyse(rows, recording, args.screen_inch, args.distance_cm)
    result.update(info)
    columns = ["start_ms", "dur_ms", "yaw", "pitch", "n", "x_pct", "y_pct", "cell"]
    idt.write_csv(video.with_name(video.stem + "-fixations.csv"), found, columns)
    text = json.dumps(result, indent=2)
    video.with_name(video.stem + "-result.json").write_text(text + "\n", encoding="utf-8")
    report = report_html(report_data(result, recording))
    video.with_name(video.stem + "-report.html").write_text(report, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(f"analysis not possible: {error}")
