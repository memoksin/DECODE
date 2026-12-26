"""Self-checks for analyze_session."""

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
