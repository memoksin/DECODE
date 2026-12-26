"""Self-checks for psychopy_log."""

import tempfile
from pathlib import Path

from psychopy_log import START_ANCHOR_LAG_S, LogError, code_window, gaze_duration_s, parse_log, snippet_interval


def fake_log(with_end_text: bool) -> list[str]:
    """A tiny log in the real layout. SYNTHETIC: times are made up, not from a participant."""
    lines = [
        "0.8\tWARNING \tsound engine",
        "",
        "100.0\tEXP \twarningStartStudy: autoDraw = False",
        "500.0\tEXP \tImage: size = array([747., 435.])",
        "500.0\tEXP \tImage: image = '..\\\\CodeSnippets\\\\Snippets\\\\LengthOfLast.png'",
        "500.0\tEXP \tImage: autoDraw = True",
        "590.0\tDATA \tKeypress: space",
        "590.5\tEXP \tImage: autoDraw = False",
        "600.0\tEXP \tImage: size = array([615., 385.])",
        "600.0\tEXP \tImage: image = '..\\\\CodeSnippets\\\\Snippets\\\\InsertSort.png'",
        "600.0\tEXP \tImage: autoDraw = True",
    ]
    if with_end_text:
        lines.append("1000.0\tEXP \ttext_15: autoDraw = True")
    return lines


def self_test() -> int:
    """Check log parsing, the snippet interval, both anchors and the gaze file ends."""
    entries = parse_log(fake_log(True))
    assert len(entries) == 11 and entries[0] == (0.8, "sound engine")
    assert snippet_interval(entries, "LengthOfLast") == (500.0, 590.5, (747, 435))
    try:
        snippet_interval(entries, "Palindrome")
    except LogError:
        pass
    else:
        raise AssertionError("a snippet that was never shown must raise")
    # InsertSort is shown but its off event is missing: the log was cut off
    try:
        snippet_interval(entries, "InsertSort")
    except LogError:
        pass
    else:
        raise AssertionError("a snippet without an off event must raise")

    # gaze lasted 880 s and the end text came at 1000 s, so recording started at 120 s on the log clock
    window = code_window(fake_log(True), 880.0, "LengthOfLast")
    assert window.anchor == "end"
    assert (window.start_s, window.end_s, window.size) == (380.0, 470.5, (747, 435))
    assert window.start_anchor_minus_end_anchor_s == -20.0  # warning closed at 100 s, recording began at 120 s
    window = code_window(fake_log(False), 880.0, "LengthOfLast")
    assert window.anchor == "start" and window.start_anchor_minus_end_anchor_s is None
    assert abs(window.start_s - (400.0 - START_ANCHOR_LAG_S)) < 1e-9

    with tempfile.TemporaryDirectory() as tmp:
        gaze = Path(tmp) / "experiment_data.csv"
        rows = [";".join(["0"] * 8 + [str(1_000_000 + step * 4000)] + ["0"]) for step in range(3)]
        gaze.write_text("\n".join(rows) + "\n\n", encoding="utf-8")  # ends with a blank line
        assert abs(gaze_duration_s(gaze) - 0.008) < 1e-9
    print("self-test ok")
    return 0
