"""DEC-104: find when a code snippet was on screen, from a Peitek et al. (2022) PsychoPy log.

  psychopy_log.py <psychopy.log> <experiment_data.csv> --snippet LengthOfLast
  psychopy_log.py --test                       self-check (stdlib only)

The PsychoPy log counts seconds from the start of the PsychoPy script; the gaze file counts seconds from
its first sample. The two clocks are tied together with a log event that happens at a known moment of
the gaze recording (method worked out for Participant01, see docs/dec-104-converter.md):

  end anchor   the end text appears in the log (TAIL_EVENT) just after the eye tracker stops, so
               recording start = end-text time - gaze file duration. Used when the log has it.
  start anchor the eye tracker starts right after the warning screen closes (HEAD_EVENT), so
               recording start = that time + START_ANCHOR_LAG_S. Used only when the log has no end
               text. The lag is the median over the 17 Developers that have both anchors
               (range 0.558-0.577 s, 20 Dec 2026), so a start-anchor window is as exact as an end one.

The snippet window is then (snippet shown - recording start, snippet hidden - recording start).
"""

import argparse
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HEAD_EVENT = "warningStartStudy: autoDraw = False"
TAIL_EVENT = "text_15: autoDraw = True"
IMAGE_ON_EVENT = "Image: autoDraw = True"
IMAGE_OFF_EVENT = "Image: autoDraw = False"
# the recording starts this long after the warning screen closes: median of (end anchor - start anchor)
# over the 17 Developers whose log has both, range 0.558-0.577 s
START_ANCHOR_LAG_S = 0.566
GAZE_TIME_COLUMN = 8  # system_time_stamp, microseconds, in experiment_data.csv
GAZE_TAIL_BYTES = 65536  # enough to hold the last complete line of the gaze file


class LogError(ValueError):
    """The log or gaze file lacks something the window needs."""


@dataclass
class CodeWindow:
    """When a snippet was on screen, in seconds of the gaze recording.

    Attributes:
        start_s: first second the snippet was shown.
        end_s: second it was replaced.
        size: snippet image (width, height) in pixels, as PsychoPy drew it.
        anchor: "end" or "start", the log event used to tie the clocks (see module docstring).
        start_anchor_minus_end_anchor_s: how far the two anchors disagree, None when there is no end text.
    """

    start_s: float
    end_s: float
    size: tuple[int, int]
    anchor: str
    start_anchor_minus_end_anchor_s: float | None


def parse_log(lines: list[str]) -> list[tuple[float, str]]:
    """(seconds, message) of every log line shaped "time <tab> LEVEL <tab> message"; other lines are skipped."""
    entries = []
    for line in lines:
        parts = line.rstrip("\n").split("\t", 2)
        if len(parts) < 3:
            continue
        try:
            seconds = float(parts[0])
        except ValueError:
            continue
        entries.append((seconds, parts[2].strip()))
    return entries


def event_times(entries: list[tuple[float, str]], message: str) -> list[float]:
    """Seconds of every log entry whose message is exactly `message`."""
    return [seconds for seconds, text in entries if text == message]


def first_match_index(entries: list[tuple[float, str]], pattern: re.Pattern) -> int | None:
    """Index of the first entry whose whole message matches the pattern, None when there is none."""
    for index, (_, text) in enumerate(entries):
        if pattern.fullmatch(text):
            return index
    return None


def snippet_interval(entries: list[tuple[float, str]], snippet: str) -> tuple[float, float, tuple[int, int]]:
    """Log seconds the snippet appeared and disappeared, and its image size.

    PsychoPy reuses one component ("Image") for every snippet, so the interval runs from the first
    "Image: autoDraw = True" after the snippet's file name is set to the next "Image: autoDraw = False".
    """
    file_pattern = re.compile(r"Image: image = '.*[\\/]" + re.escape(snippet) + r"\.png'")
    size_pattern = re.compile(r"Image: size = array\(\[\s*([\d.]+),\s*([\d.]+)\]\)")
    index = first_match_index(entries, file_pattern)
    if index is None:
        raise LogError(f"{snippet} never shown in the log")
    size_match = None
    for _, text in entries[max(0, index - 3) : index]:
        size_match = size_pattern.fullmatch(text) or size_match
    if size_match is None:
        raise LogError(f"no image size next to {snippet}")
    size = (round(float(size_match.group(1))), round(float(size_match.group(2))))
    after = entries[index:]
    shown = [seconds for seconds, text in after if text == IMAGE_ON_EVENT]
    hidden = [seconds for seconds, text in after if text == IMAGE_OFF_EVENT]
    if not shown or not hidden:
        raise LogError(f"{snippet} has no on/off event (log cut off?)")
    return shown[0], hidden[0], size


def gaze_duration_s(gaze_path: Path) -> float:
    """Seconds between the first and the last sample of experiment_data.csv (reads only both ends)."""
    with gaze_path.open("rb") as source:
        first_line = source.readline().decode("utf-8", errors="replace")
        size = source.seek(0, 2)
        source.seek(max(0, size - GAZE_TAIL_BYTES))
        tail = source.read().decode("utf-8", errors="replace")
    first = int(first_line.split(";")[GAZE_TIME_COLUMN])
    # the file may end with a blank or half-written line: take the last one with a usable stamp
    for line in reversed(tail.split("\n")):
        parts = line.split(";")
        if len(parts) > GAZE_TIME_COLUMN and parts[GAZE_TIME_COLUMN].isdigit():
            return (int(parts[GAZE_TIME_COLUMN]) - first) / 1e6
    raise LogError(f"no complete sample at the end of {gaze_path.name}")


def code_window(log_lines: list[str], gaze_duration: float, snippet: str) -> CodeWindow:
    """Gaze-clock window of a snippet from the log lines and the gaze file duration."""
    entries = parse_log(log_lines)
    shown, hidden, size = snippet_interval(entries, snippet)
    head = event_times(entries, HEAD_EVENT)
    tail = event_times(entries, TAIL_EVENT)
    if not head and not tail:
        raise LogError("log has neither the warning screen nor the end text")
    head_start = head[0] if head else None
    tail_start = tail[-1] - gaze_duration if tail else None
    if tail_start is not None:
        anchor, recording_start = "end", tail_start
    else:
        anchor, recording_start = "start", head_start + START_ANCHOR_LAG_S
    disagreement = None if head_start is None or tail_start is None else head_start - tail_start
    return CodeWindow(shown - recording_start, hidden - recording_start, size, anchor, disagreement)


def find_window(log_path: Path, gaze_path: Path, snippet: str) -> CodeWindow:
    """code_window() from the two files of one Developer."""
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    return code_window(lines, gaze_duration_s(gaze_path), snippet)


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


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", nargs="?", type=Path, help="PsychoPy .log of one Developer")
    parser.add_argument("gaze", nargs="?", type=Path, help="experiment_data.csv of the same Developer")
    parser.add_argument("--snippet", default="LengthOfLast", help="snippet file name without .png")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if args.log is None or args.gaze is None:
        parser.error("a log and a gaze file are required (or --test)")
    window = find_window(args.log, args.gaze, args.snippet)
    print(window)
    return 0


if __name__ == "__main__":
    sys.exit(main())
