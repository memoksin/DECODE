"""Self-checks for analyze_session."""

import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import analyze_session
import numpy as np
from analyze_session import analyse, dot_windows, report_data, report_html


def synthetic_recording():
    """A session with known gaze: visual angles map to known points on a 1000 x 500 page."""
    events = [{"t_ms": 0.0, "type": "window_size", "width": 1000, "height": 500}]
    rows = []

    def look_at(x_px, y_px, start_ms, duration_ms):
        for time_ms in np.arange(start_ms, start_ms + duration_ms, 1000 / 30):
            scale = 15.6 * 25.4 / np.hypot(1000, 500)
            yaw, pitch = np.degrees(np.arctan(np.array([x_px - 500, y_px - 250]) * scale / 600))
            rows.append({"t_ms": round(float(time_ms), 1), "yaw": yaw, "pitch": pitch})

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


def with_paths(experienced, novice):
    """Use short reference paths, so the length of a synthetic reading can be compared with them."""
    folder = Path(tempfile.mkdtemp())
    paths = folder / "paths.json"
    paths.write_text(json.dumps({"code": "Code A", "paths": {"experienced": experienced, "novice": novice}}))
    snippet = dict(analyze_session.SNIPPETS["LengthOfLast"], paths=paths)
    return patch.dict(analyze_session.SNIPPETS, {"LengthOfLast": snippet})


def check_short_reading():
    """A reading shorter than the shorter reference path gets no class. The limit comes from the paths file."""
    rows, recording = synthetic_recording()  # reads A, E, I: three visits
    for shorter, too_short in (("AE", False), ("AEI", False), ("AEIA", True)):
        for paths in ((shorter, shorter + "BCD"), (shorter + "BCD", shorter)):
            with with_paths(*paths):
                result, _ = analyse(rows, recording, 15.6, 60)
            assert result["insufficient_reading"] is too_short, (paths, result)
            assert (result["prediction"] is None) is too_short, (paths, result)
            assert (result["similarity_percent"] is None) is too_short, (paths, result)
            assert result["reliable"] is not too_short, (paths, result)
    assert result["reading_visits"] == 3 and result["reading_visits_needed"] == 4, result
    assert "too short" in result["unreliable_reasons"][0], result

    # repeated cells are one visit: A A E I is still three
    assert analyze_session.is_short_reading("AAEI", {"experienced": "AEIA", "novice": "AEIAB"})
    assert analyze_session.is_short_reading("", {"experienced": "A", "novice": "AB"})
    assert not analyze_session.is_short_reading("AEIA", {"experienced": "AEIA", "novice": "AEIAB"})

    # nothing on the code: the gaze stays in the white margin
    outside = [dict(row, yaw=-40.0) if 13000 <= row["t_ms"] < 15000 else row for row in rows]
    result, _ = analyse(outside, recording, 15.6, 60)
    assert result["sequence"] == "" and result["insufficient_reading"] and result["prediction"] is None, result


def check_attention():
    """A hidden page makes the result unreliable; the share of frames with a face is reported, not judged."""
    rows, recording = synthetic_recording()

    def hidden_at(time_ms):
        events = [*recording["events"], {"t_ms": time_ms, "type": "page_hidden"}]
        return dict(recording, events=sorted(events, key=lambda event: event["t_ms"]))

    with with_paths("AEI", "AEB"):
        for time_ms in (5000.0, 14000.0, 16000.0):
            result, _ = analyse(rows, hidden_at(time_ms), 15.6, 60)
            assert not result["reliable"], (time_ms, result)
            assert result["unreliable_reasons"] == ["The Developer left this page during the session."], result
        result, _ = analyse(rows, hidden_at(-10.0), 15.6, 60)  # before the last calibration try
        assert result["reliable"], result

        reading = [row for row in rows if 13000 <= row["t_ms"] <= 15000]
        lost = {row["t_ms"] for row in reading[::2]}
        half = [dict(row, yaw="", pitch="") if row["t_ms"] in lost else row for row in rows]
        result, _ = analyse(half, recording, 15.6, 60)
    developer = report_data(result, recording)["sessions"][0]["developers"][0]
    assert developer["reading_frames"] == len(reading), developer
    assert developer["reading_frames_with_face"] == len(reading) - len(lost), developer


def check_cache():
    """Only reuse gaze-nc angles with matching geometry and sampling."""
    rows, recording = synthetic_recording()
    with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
        video = Path(folder) / "demo.webm"
        video.with_suffix(".json").write_text(json.dumps(recording), encoding="utf-8")
        args = ["analyze_session.py", str(video), "--step", "3"]
        with (
            patch.object(analyze_session.gaze_nc, "gaze_of", return_value=(rows, {})) as infer,
            patch("sys.argv", args),
        ):
            analyze_session.main()
        source, dots, screen, keep, step = infer.call_args.args
        assert source == video.resolve() and len(dots) == 17 and step == 3 and screen.distance_mm == 600
        assert keep(750) and keep(9750) and keep(14000) and keep(15750)
        assert not keep(200) and not keep(9200) and not keep(19500)
        (video.parent / "demo-result.json").rename(video.parent / "initial-result.json")
        reuse = [*args, "--reuse"]
        with patch("sys.argv", reuse):
            analyze_session.main()
        result = json.loads((video.parent / "demo-result.json").read_text(encoding="utf-8"))
        assert result["gaze_model"] == "gaze-nc" and result["sequence"] == "AEI"
        for option, value in [("--screen-inch", "17"), ("--distance-cm", "70"), ("--step", "2")]:
            with (
                patch("sys.argv", [*reuse, option, value]),
                np.testing.assert_raises_regex(ValueError, "geometry or sampling"),
            ):
                analyze_session.main()
        changed = dict(recording, events=[dict(recording["events"][0], width=900), *recording["events"][1:]])
        video.with_suffix(".json").write_text(json.dumps(changed), encoding="utf-8")
        with patch("sys.argv", reuse), np.testing.assert_raises_regex(ValueError, "geometry or sampling"):
            analyze_session.main()
        video.with_suffix(".json").write_text(json.dumps(recording), encoding="utf-8")
        (video.parent / "demo-gaze-nc.csv").rename(video.parent / "demo-gaze.csv")
        with patch("sys.argv", reuse), np.testing.assert_raises(FileNotFoundError):
            analyze_session.main()


def self_test():
    """Check the sequence, the error, the reliability rules and the report on a session with known gaze."""
    import runpy

    check_video = runpy.run_path(str(Path(__file__).with_name("session_video.py")))["check_video"]
    check_video(synthetic_recording()[1])
    check_cache()
    check_short_reading()
    check_attention()
    with with_paths("AEI", "AEB"):  # the synthetic reading has three visits
        check_analysis()


def check_analysis():
    """Check errors, reliability reasons and the report when the reading is long enough."""
    rows, recording = synthetic_recording()
    dots = dot_windows(recording["events"])
    with np.testing.assert_raises_regex(ValueError, "invalid screen size"):
        analyze_session.session_screen(dict(recording, screen={"width": 0, "height": 500}), dots, 15.6, 60)
    with np.testing.assert_raises_regex(ValueError, "viewing distance"):
        analyze_session.session_screen(recording, dots, 15.6, np.nan)
    bigger = dict(recording, screen={"width": 2000, "height": 1000})
    screen = analyze_session.session_screen(bigger, dot_windows(recording["events"]), 15.6, 60)
    np.testing.assert_allclose(
        screen.target({"x_px": 100, "y_px": 50}), np.array([400, -200]) * 15.6 * 25.4 / np.hypot(2000, 1000)
    )
    result, found = analyse(rows, recording, 15.6, 60)
    assert result["sequence"] == "AEI" and len(found) == 4, (result, found)
    assert result["gaze_error_deg"]["before_reading"] < 0.1 and result["reliable"], result
    assert result["prediction"] in ("novice", "experienced", "undecided")

    missing = [event for event in recording["events"] if event["t_ms"] <= 15000]
    result, _ = analyse(rows, dict(recording, events=missing), 15.6, 60)
    assert not result["reliable"] and result["unreliable_reasons"] == [
        "The gaze error after reading could not be measured."
    ]
    resized = recording["events"] + [{"type": "window_size", "t_ms": 13500, "width": 900, "height": 500}]
    result, _ = analyse(rows, dict(recording, events=sorted(resized, key=lambda event: event["t_ms"])), 15.6, 60)
    assert not result["reliable"] and result["unreliable_reasons"] == ["The window size changed after calibration."]

    # the head moved during reading: the check after reading must catch it
    shifted = [dict(row, yaw=row["yaw"] + 8) if row["t_ms"] >= 15000 else row for row in rows]
    result, _ = analyse(shifted, recording, 15.6, 60)
    assert not result["reliable"] and "after reading" in result["unreliable_reasons"][0], result

    # an older, bad calibration try must not be used
    old_try = [
        {"t_ms": -2000.0, "type": "calibration_start"},
        {"t_ms": -2000.0, "type": "dot_start", "set": "calibration", "x_px": 1, "y_px": 1},
        {"t_ms": -1000.0, "type": "dot_end"},
    ]
    assert len(dot_windows(old_try + recording["events"])) == 17

    no_calibration = [event for event in recording["events"] if event.get("set") != "calibration"]
    with np.testing.assert_raises_regex(ValueError, "no calibration"):
        analyse(rows, dict(recording, events=no_calibration), 15.6, 60)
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
