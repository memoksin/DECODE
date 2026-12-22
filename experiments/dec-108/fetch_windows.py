"""DEC-108: download only the Code A part of every gaze recording (about 8 MB instead of 370 MB each).

  fetch_windows.py [--rec rec]
  fetch_windows.py --test                        self-check (stdlib only, no network)

Reads the public Peitek et al. (2022) dataset (OSF 4hjbd) with HTTP range requests. For every Code A
reader it writes rec/ParticipantNN/<PsychoPy log> and rec/ParticipantNN/experiment_data.csv. The second
file holds the first sample, the samples around the snippet and the end of the recording. DEC-104's
batch_fixations.py needs nothing else, so it finds the same window as in the full file. Next step:
  python experiments/dec-104/batch_fixations.py --rec rec --out rec/out
"""

import argparse
import json
import sys
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dec-104"))

import batch_fixations as batch
import psychopy_log

OSF_FILES = "https://api.osf.io/v2/nodes/4hjbd/files/osfstorage/"
GAZE_FILE = "experiment_data.csv"
FOLDER_OF_PARTICIPANT = {19: 18}  # recording 019 sits in the dataset folder Participant18 (DEC-87)
SNIPPET = "LengthOfLast"
MARGIN_S = 1.0  # extra samples on both sides; batch_fixations.py cuts the exact window
PROBE_BYTES = 4096  # several complete lines (one line is about 370 bytes)
TIMEOUT_S = 60

# Returns the bytes first..last (inclusive) of a file
Reader = Callable[[int, int], bytes]


def fetch(url: str, byte_range: tuple[int, int] | None = None) -> bytes:
    """Download a URL, or only a byte range of it."""
    request = urllib.request.Request(url)
    if byte_range:
        request.add_header("Range", f"bytes={byte_range[0]}-{byte_range[1]}")
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        if byte_range and response.status != 206:
            raise RuntimeError(f"{url}: server ignored the byte range")
        return response.read()


def list_folder(url: str) -> list[dict]:
    """All entries of an OSF folder, following its pages."""
    entries = []
    while url:
        page = json.loads(fetch(url))
        entries += page["data"]
        url = page["links"]["next"]
    return entries


def children_url(entries: list[dict], name: str) -> str | None:
    """API address of a subfolder's content, None when there is no such folder."""
    for entry in entries:
        if entry["attributes"]["name"] == name:
            return entry["relationships"]["files"]["links"]["related"]["href"]
    return None


def first_stamp(block: bytes) -> int:
    """Time stamp (microseconds) of the first complete line in a block cut at a random byte."""
    line = block.split(b"\n")[1]
    return int(line.split(b";")[psychopy_log.GAZE_TIME_COLUMN])


def offset_before(read: Reader, size: int, stamp: int) -> int:
    """Byte position at most one probe before the first sample at or after the stamp."""
    low, high = 0, size - PROBE_BYTES
    while high - low > PROBE_BYTES:
        middle = (low + high) // 2
        if first_stamp(read(middle, middle + PROBE_BYTES - 1)) < stamp:
            low = middle
        else:
            high = middle
    return low


def sparse_gaze(read: Reader, size: int, log_lines: list[str]) -> bytes:
    """First sample, the samples around the snippet, and the end of the recording."""
    first_line = read(0, PROBE_BYTES - 1).split(b"\n")[0]
    tail = read(size - psychopy_log.GAZE_TAIL_BYTES, size - 1).split(b"\n", 1)[1]
    start = int(first_line.split(b";")[psychopy_log.GAZE_TIME_COLUMN])
    last_line = tail.rstrip(b"\n").split(b"\n")[-1]
    duration = (int(last_line.split(b";")[psychopy_log.GAZE_TIME_COLUMN]) - start) / 1e6
    window = psychopy_log.code_window(log_lines, duration, SNIPPET)
    begin = offset_before(read, size, start + int((window.start_s - MARGIN_S) * 1e6))
    end = offset_before(read, size, start + int((window.end_s + MARGIN_S) * 1e6)) + 2 * PROBE_BYTES
    # both ends are cut inside a line, so the first and the last piece are dropped
    middle = read(max(begin, len(first_line) + 1), min(end, size - 1)).split(b"\n")[1:-1]
    return b"\n".join([first_line, *middle, tail])


def fetch_developer(raw_data: list[dict], number: int, rec: Path) -> str:
    """Write both files of one Developer and return a status line."""
    folder = children_url(raw_data, f"Participant{FOLDER_OF_PARTICIPANT.get(number, number):02d}")
    files = {entry["attributes"]["name"]: entry for entry in list_folder(folder)}
    if GAZE_FILE not in files:
        return f"P{number:02d} no gaze file in the dataset"
    log_name = next(name for name in sorted(files) if name.endswith(".log"))
    log = fetch(files[log_name]["links"]["download"])
    # ask OSF once for the storage address, so the range requests skip the redirect
    with urllib.request.urlopen(files[GAZE_FILE]["links"]["download"], timeout=TIMEOUT_S) as response:
        storage_url = response.url
    size = files[GAZE_FILE]["attributes"]["size"]
    gaze = sparse_gaze(
        lambda first, last: fetch(storage_url, (first, last)),
        size,
        log.decode("utf-8", errors="replace").splitlines(),
    )
    target = rec / f"Participant{number:02d}"
    target.mkdir(parents=True, exist_ok=True)
    (target / log_name).write_bytes(log)
    (target / GAZE_FILE).write_bytes(gaze)
    return f"P{number:02d} {len(gaze) / 1e6:.1f} MB"


def run(rec: Path) -> None:
    """Download the Code A part of every reader."""
    raw_data = list_folder(children_url(list_folder(OSF_FILES), "raw_data"))
    numbers = [person["number"] for person in batch.load_participants(batch.DEFAULT_PARTICIPANTS, "A")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for status in pool.map(lambda number: fetch_developer(raw_data, number, rec), numbers):
            print(status, flush=True)


def self_test() -> None:
    """Check that the sparse file gives the same window samples as the full file (SYNTHETIC)."""
    start = 5_000_000
    lines = [f"{'0;' * psychopy_log.GAZE_TIME_COLUMN}{start + 4000 * step};{'x' * 60}" for step in range(220_000)]
    data = ("\n".join(lines) + "\n").encode()
    sparse = sparse_gaze(lambda first, last: data[first : last + 1], len(data), psychopy_log.fake_log(True))
    kept = sparse.decode().rstrip("\n").split("\n")
    # the recording is 880 s long and starts at 120 s on the log clock: Code A is on screen from 380 to 470.5 s
    window = lines[380 * 250 : int(470.5 * 250)]
    assert set(window) <= set(kept) and kept[0] == lines[0] and kept[-1] == lines[-1]
    assert len(kept) < len(lines) / 5
    print("self-test ok")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rec", type=Path, default=HERE / "rec")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        self_test()
    else:
        run(args.rec)


if __name__ == "__main__":
    main()
