"""DEC-70: one session recording + its session JSON -> similarity to both group paths, as a result JSON.

  analyze_video_demo.py app/mirotalk/app/rec/Rec_X.webm           writes Rec_X-gaze.csv and Rec_X-result.json
  analyze_video_demo.py app/mirotalk/app/rec/Rec_X.webm --reuse   use the gaze CSV of an earlier run
  analyze_video_demo.py --test                                    self-check (numpy only, SYNTHETIC gaze)

Needs no server: only the video, the JSON written by web/session.html next to it, and the saved Code A
paths (DEC-68). Run from the repo root with the DEC-45 environment:
  uv run --project experiments/dec-45 --python 3.12 python experiments/dec-70/analyze_video_demo.py <video>

Steps: gaze per frame (DEC-84, L2CS-Net) -> calibration on the 9 points -> error on the check points ->
fixations while the code was shown -> 3x3 cells (DEC-66) -> similarity (DEC-68) to the two trending paths
of the reference readers (DEC-68). The result is "unreliable" when the measured gaze error is above half
a grid cell (DEC-101) or the reading is too short to compare. It is not a validated classification: see DISCLAIMER.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

EXPERIMENTS = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(EXPERIMENTS / folder) for folder in ("dec-66", "dec-84", "dec-109")]
sys.path.insert(0, str(EXPERIMENTS.parent / "src/sta"))

import accuracy
import fixations as dec84
import permutation
import predict
import to_aoi

CODE_NAME = "LengthOfLast"  # This standalone page shows Code A.
REFERENCE_VARIANT = "drop"  # fixations outside the code are dropped, as to_aoi.py does for the session
CHECK_PHASES = {1: "before_reading", 2: "after_reading"}  # event round -> name in the result
DISCLAIMER = (
    "Research prototype. The similarities describe one reading and do not classify the Developer: on the reference "
    "data the method is not consistently better than chance (DEC-102)."
)


def rows_between(rows, start_ms, end_ms):
    """Gaze rows whose time is in [start_ms, end_ms)."""
    return [row for row in rows if start_ms <= float(row["t_ms"]) < end_ms]


def count_faces(rows):
    """Number of gaze rows in which a face was found."""
    return sum(row["yaw"] not in ("", None) for row in rows)


def check_error(rows, events, to_screen):
    """Gaze error on one phase of check points, which were not used to fit the calibration.

    Returns:
        points shown, points with a fixation, and the median error in percent of the screen (None without fixations).
    """
    scores = []
    for event in events:
        # Fixations are found per point, so none can bridge the frames skipped between two points.
        window = rows_between(rows, event["use_from_ms"], event["offset_ms"])
        scores.append(accuracy.score_point(dec84.fixations(window, to_screen), event))
    scored = [score for score in scores if score["n_fix"]]
    result = {"points": len(events), "points_with_fixation": len(scored), "error_x_pct": None, "error_y_pct": None}
    if scored:
        result["error_x_pct"] = round(float(np.median([score["err_x_pct"] for score in scored])), 1)
        result["error_y_pct"] = round(float(np.median([score["err_y_pct"] for score in scored])), 1)
    return result


def error_problem(name, check, limit_x, limit_y):
    """Why one phase of check points makes the session unreliable, or None."""
    if check["points_with_fixation"] <= check["points"] / 2:
        return f"{name}: gaze was found on only {check['points_with_fixation']} of {check['points']} check points"
    if check["error_x_pct"] > limit_x or check["error_y_pct"] > limit_y:
        return (
            f"{name}: gaze error {check['error_x_pct']}% x {check['error_y_pct']}% of the screen "
            f"is above half a cell ({limit_x}% x {limit_y}%)"
        )
    return None


def cell_letters(fixations, panel, image_size):
    """Grid cell letter of each fixation, None outside the code panel."""
    letters = []
    for fixation in fixations:
        cell = to_aoi.image_cell(fixation["x_pct"], fixation["y_pct"], panel, image_size)
        letters.append(None if cell is None else predict.AOI_LETTERS[cell])
    return letters


def reference_paths(fixations_path=None):
    """Use the application's Code A paths unless an explicit reference CSV is supplied."""
    if fixations_path is None:
        saved = json.loads(predict.PATHS_FILE.read_text(encoding="utf-8"))
        if saved["code"] != "Code_A" or saved["grid"] != "3x3":
            raise ValueError("Expected Code_A reference paths on a 3x3 grid")
        return saved["paths"]

    fixations = permutation.convert.read_fixations(fixations_path)
    groups = permutation.load_groups(fixations, permutation.VARIANTS[REFERENCE_VARIANT])
    paths = {}
    for group, members in groups.items():
        if not members:
            raise ValueError(f"Code A has no usable {group} fixations")
        readers = predict.Group({name: predict.fixations_of(rows) for name, rows in members.items()})
        paths[group] = readers.selected_path(None)[0]
    return paths


def analyse(rows, session, paths):
    """Turn gaze rows and the session JSON into the result dict (see docs/dec-70-video-demosu.md for the fields)."""
    events, code = session["events"], session["code"]
    reading = rows_between(rows, code["onset_ms"], code["offset_ms"])
    left, top, right, bottom = code["panel_pct"]
    limit_x, limit_y = round((right - left) / 6, 1), round((bottom - top) / 6, 1)
    result = {
        "version": 1,
        "session_id": session.get("session_id"),
        "recording": session.get("recording"),
        "code": code["snippet"],
        "status": "unreliable",
        "reasons": [],
        "closer_to": None,
        "similarity_pct": None,
        "sequence": "",
        "trending_paths": paths,
        "gaze_error": {"limit_x_pct": limit_x, "limit_y_pct": limit_y},
        "reading": {
            "duration_ms": round(code["offset_ms"] - code["onset_ms"]),
            "frames": len(reading),
            "frames_with_face": count_faces(reading),
        },
        "panel_pct": code["panel_pct"],
        "fixations": [],
        "disclaimer": DISCLAIMER,
    }
    calibration_rows = [
        row
        for event in events
        if event["set"] == "calib"
        for row in rows_between(rows, event["use_from_ms"], event["offset_ms"])
    ]
    if count_faces(calibration_rows) < dec84.MIN_CALIB_FRAMES:
        result["reasons"].append(f"calibration: a face was found in only {count_faces(calibration_rows)} frames")
        return result
    to_screen, _ = accuracy.fit_calibration(rows, events)

    for phase, name in CHECK_PHASES.items():
        points = [event for event in events if event["set"] == "eval" and event["round"] == phase]
        check = check_error(rows, points, to_screen)
        result["gaze_error"][name] = check
        problem = error_problem(name, check, limit_x, limit_y)
        if problem:
            result["reasons"].append(problem)

    found = dec84.fixations(reading, to_screen)
    letters = cell_letters(found, code["panel_pct"], permutation.IMAGE_SIZE)
    result["fixations"] = [
        {
            "start_ms": round(fixation["start_ms"] - code["onset_ms"], 1),
            "dur_ms": fixation["dur_ms"],
            "x_pct": float(fixation["x_pct"]),
            "y_pct": float(fixation["y_pct"]),
            "aoi": letter,
        }
        for fixation, letter in zip(found, letters, strict=True)
    ]
    result["reading"]["fixations"] = len(found)
    result["reading"]["fixations_outside_code"] = letters.count(None)
    # Collapse only the comparison string, not the fixation records.
    result["sequence"] = predict.merge_repeats("".join(letter for letter in letters if letter))
    if not result["sequence"]:
        result["reasons"].append("reading: no fixation on the code")
        return result

    prediction = predict.predict(result["sequence"], {"code": "Code_A", "paths": paths})
    result["similarity_pct"] = prediction["similarity_percent"]
    shortest_path = min(len(path) for path in paths.values())
    if len(result["sequence"]) < shortest_path:
        # Edit distance can favour the shorter reference for a very short reading.
        result["reasons"].append(
            f"reading: {len(result['sequence'])} cell visits, fewer than the shorter trending path ({shortest_path})"
        )
    if not result["reasons"]:
        result.update(status="ok", closer_to=prediction["prediction"])
    return result


def load_session(video):
    """Read the session JSON next to the video; stop when it is missing or about another snippet."""
    path = video.with_suffix(".json")
    if not path.exists():
        sys.exit(f"missing {path.name} next to the video: the session was not completed")
    session = json.loads(path.read_text(encoding="utf-8"))
    if session["code"]["snippet"] != CODE_NAME:
        sys.exit(f"{path.name}: no reference readers for {session['code']['snippet']}, only for {CODE_NAME}")
    return session


def last_frame_ms(video):
    """Time of the last video frame, counted from the first one as gaze_of does."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    first_ms, last_ms = None, None
    while capture.grab():
        last_ms = capture.get(cv2.CAP_PROP_POS_MSEC)
        if first_ms is None:
            first_ms = last_ms
    capture.release()
    if first_ms is None:
        sys.exit(f"could not read any frame from {video}")
    return last_ms - first_ms


def on_video_clock(session, last_ms):
    """Move the session times to the video clock.

    Chrome's first video frame can be up to 0.17 s away from the moment the recorder was started, and the gap
    differs per session. The last frame stays within 0.06 s of the moment it was stopped (session-test.js),
    so both clocks are joined there.
    """
    shift = last_ms - session["recording_stopped_ms"]

    def moved(item):
        """Copy of an event or of the code entry with its times shifted."""
        return {key: value + shift if key.endswith("_ms") else value for key, value in item.items()}

    return {**session, "events": [moved(event) for event in session["events"]], "code": moved(session["code"])}


def session_gaze(video, session, reuse):
    """Gaze rows of the frames the analysis needs, computed or read from the CSV of an earlier run."""
    gaze_csv = video.with_name(video.stem + "-gaze.csv")
    if reuse:
        return dec84.read_gaze_csv(gaze_csv), {}
    windows = [(event["use_from_ms"], event["offset_ms"]) for event in session["events"]]
    windows.append((session["code"]["onset_ms"], session["code"]["offset_ms"]))

    def is_needed(time_ms):
        """True inside a point window or while the code was shown; L2CS is too slow for the other frames."""
        return any(start <= time_ms < end for start, end in windows)

    rows, info = dec84.gaze_of(video, keep=is_needed)
    dec84.write_csv(gaze_csv, rows, ["t_ms", "yaw", "pitch"])
    return rows, info


def synthetic_session(reading_targets, check_shift=0.0):
    """Gaze that is linear in screen position, with known targets (SYNTHETIC, no recording).

    Args:
        reading_targets: screen fractions looked at during reading, 500 ms each.
        check_shift: gaze offset on the check points after reading, as a fraction of the screen height.
    """
    rng = np.random.default_rng(70)
    rows, events, time_ms = [], [], 0.0

    def look_at(fx, fy, duration_ms):
        """Append the gaze rows of one target at 30 fps."""
        nonlocal time_ms
        for _ in range(round(duration_ms / 33.3)):
            yaw, pitch = 40 * fx - 20 + rng.normal(0, 0.3), 12 - 25 * fy + rng.normal(0, 0.3)
            rows.append({"t_ms": time_ms, "yaw": yaw, "pitch": pitch})
            time_ms += 33.3

    def show(point_set, phase, points, shift=0.0):
        """Show points for 2 s each and log their events."""
        for idx, (fx, fy) in enumerate(points):
            onset = time_ms
            look_at(fx, fy + shift, 2000)
            event = {"set": point_set, "round": phase, "idx": idx, "fx": fx, "fy": fy}
            events.append({**event, "use_from_ms": onset + 500, "offset_ms": time_ms})

    checks = [(0.3, 0.3), (0.7, 0.3), (0.3, 0.7), (0.7, 0.7)]
    show("calib", 1, [(x, y) for y in (0.1, 0.5, 0.9) for x in (0.1, 0.5, 0.9)])
    show("eval", 1, checks)
    reading_start = time_ms
    for fx, fy in reading_targets:
        look_at(fx, fy, 500)
    code = {"snippet": CODE_NAME, "onset_ms": reading_start, "offset_ms": time_ms, "panel_pct": [10, 10, 90, 90]}
    show("eval", 2, checks, check_shift)
    return rows, {"events": events, "code": code}


def self_test():
    """Check the cells, the measured error and every way a session becomes unreliable (SYNTHETIC)."""
    paths = {"novice": "ABC", "experienced": "AEI"}
    # A, A again on another spot, E, outside the panel, I
    targets = [(0.2, 0.2), (0.3, 0.3), (0.5, 0.5), (0.02, 0.5), (0.8, 0.8)]
    rows, session = synthetic_session(targets)
    saved = json.loads(predict.PATHS_FILE.read_text(encoding="utf-8"))
    assert saved["code"] == "Code_A" and saved["grid"] == "3x3"
    demo = analyse(rows, session, reference_paths())
    assert demo["trending_paths"] == saved["paths"]
    assert demo["similarity_pct"] == predict.predict("AAEI", saved)["similarity_percent"]
    assert demo["closer_to"] is None and demo["status"] == "unreliable"
    with tempfile.TemporaryDirectory() as folder:
        csv_path = Path(folder) / "fixations.csv"
        csv_path.write_text(
            "developer,code,group,x,y,duration_ms\n"
            "N1,Code A,novice,20,20,100\nN1,Code A,novice,20,20,200\nN1,Code A,novice,350,20,120\n"
            "E1,Code A,experienced,20,20,100\nE1,Code A,experienced,350,220,120\n",
            encoding="utf-8",
        )
        assert reference_paths(csv_path) == {"novice": "AB", "experienced": "AE"}
    result = analyse(rows, session, paths)
    assert result["status"] == "ok" and result["reasons"] == [], result
    assert result["sequence"] == "AEI" and result["closer_to"] == "experienced", result
    assert result["similarity_pct"]["experienced"] == 100.0
    assert result["reading"]["fixations_outside_code"] == 1
    assert result["gaze_error"]["after_reading"]["error_y_pct"] < 2
    json.dumps(result)

    # The gaze moved by 20% of the height after calibration: more than half a cell (13.3%)
    result = analyse(*synthetic_session(targets, check_shift=0.2), paths)
    assert result["status"] == "unreliable" and result["closer_to"] is None, result
    assert len(result["reasons"]) == 1 and result["reasons"][0].startswith("after_reading"), result

    result = analyse(*synthetic_session(targets[:3]), paths)
    assert result["sequence"] == "AE" and result["closer_to"] is None, result
    assert result["reasons"] == ["reading: 2 cell visits, fewer than the shorter trending path (3)"], result

    result = analyse(*synthetic_session([(0.02, 0.5)]), paths)
    assert result["reasons"] == ["reading: no fixation on the code"], result

    moved = on_video_clock({**session, "recording_stopped_ms": 1000.0}, 1150.0)
    assert moved["code"]["onset_ms"] == session["code"]["onset_ms"] + 150
    assert moved["events"][0]["use_from_ms"] == 650 and moved["events"][0]["fx"] == 0.1
    assert session["events"][0]["use_from_ms"] == 500

    no_face = [{**row, "yaw": "", "pitch": ""} for row in rows]
    result = analyse(no_face, session, paths)
    assert result["status"] == "unreliable" and "only 0 frames" in result["reasons"][0], result
    print("self-test ok")


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--reference", type=Path, help="rebuild W4A paths from a Code A fixations.csv")
    parser.add_argument("--reuse", action="store_true", help="use the gaze CSV of an earlier run")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
        return
    if args.video is None:
        parser.error("video path required")
    video = args.video.resolve()
    session = load_session(video)
    if args.reference is not None and not args.reference.is_file():
        sys.exit(f"missing {args.reference}: see docs/dec-109-robustness.md for how to build it")
    paths = reference_paths(args.reference)

    started = time.perf_counter()
    session = on_video_clock(session, last_frame_ms(video))
    rows, info = session_gaze(video, session, args.reuse)
    result = analyse(rows, session, paths)
    result["processing"] = {**info, "seconds": round(time.perf_counter() - started, 1)}
    out = video.with_name(video.stem + "-result.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "fixations"}, indent=2))
    print(f"written {out}")


if __name__ == "__main__":
    main()
