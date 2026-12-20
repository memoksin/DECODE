"""Download the raw files of the Code A participants from OSF (project 4hjbd).

Per participant it fetches experiment_data.csv plus the PsychoPy .log and .csv.
The large .fif and .psydat files are skipped. Files that already exist locally
are skipped, so the script can be re-run after an interrupted download.

Needs `pip install osfclient`. Run from the repo root:
    python experiments/dec-104/download_osf.py
    python experiments/dec-104/download_osf.py --test
"""

import argparse
import subprocess
from pathlib import Path

OSF_PROJECT = "4hjbd"
OSF_PREFIX = "osfstorage\\"
OUTPUT_ROOT = Path("experiments/dec-104/rec")
KEPT_EXTENSIONS = (".csv", ".log")

# Code A participants after DEC-87 (19 experienced, 18 novice).
PARTICIPANTS = [
    1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 19, 22, 24, 25, 28, 35, 36,
    37, 38, 41, 42, 46, 50, 55, 58, 59, 60, 62, 63, 66, 67, 68, 70, 71,
]  # fmt: skip

# Participant 19 sits in the OSF folder Participant18 (its files are named 019_*).
OSF_FOLDER_OF_PARTICIPANT = {19: 18}


def osf_folder_name(participant):
    """Return the OSF folder name that holds this participant's files."""
    number = OSF_FOLDER_OF_PARTICIPANT.get(participant, participant)
    return f"Participant{number:02d}"


def local_folder_name(participant):
    """Return the local folder name, always numbered by participant."""
    return f"Participant{participant:02d}"


def select_files(listing_lines):
    """Pick the files to download from the `osf ls` output.

    Returns:
        List of (remote_path, local_path) pairs.
    """
    local_folder_of_osf_folder = {osf_folder_name(p): local_folder_name(p) for p in PARTICIPANTS}
    selected = []
    for line in listing_lines:
        remote_path = line.strip().removeprefix(OSF_PREFIX)
        parts = remote_path.split("/")
        if len(parts) != 3 or parts[0] != "raw_data":
            continue
        _, osf_folder, file_name = parts
        if osf_folder not in local_folder_of_osf_folder:
            continue
        if not file_name.endswith(KEPT_EXTENSIONS):
            continue
        local_path = OUTPUT_ROOT / local_folder_of_osf_folder[osf_folder] / file_name
        selected.append((remote_path, local_path))
    return selected


def participants_without_gaze_file(selected):
    """Return the participant folders that have no experiment_data.csv."""
    folders_with_gaze = {
        local_path.parent.name for _, local_path in selected if local_path.name == "experiment_data.csv"
    }
    return [local_folder_name(p) for p in PARTICIPANTS if local_folder_name(p) not in folders_with_gaze]


def list_osf_files():
    """Run `osf ls` and return its output lines."""
    result = subprocess.run(["osf", "-p", OSF_PROJECT, "ls"], capture_output=True, text=True, check=True)
    return result.stdout.splitlines()


def download_all(selected):
    """Fetch every selected file, skipping finished ones. Returns failed remote paths.

    A file is downloaded under a .part name and renamed only when the download
    succeeded, so an interrupted download is never mistaken for a finished file.
    """
    failed = []
    for index, (remote_path, local_path) in enumerate(selected, start=1):
        if local_path.exists() and local_path.stat().st_size > 0:
            print(f"[{index}/{len(selected)}] skip (exists) {local_path}")
            continue
        local_path.parent.mkdir(parents=True, exist_ok=True)
        part_path = local_path.with_name(local_path.name + ".part")
        print(f"[{index}/{len(selected)}] {remote_path}")
        result = subprocess.run(["osf", "-p", OSF_PROJECT, "fetch", remote_path, str(part_path)], check=False)
        if result.returncode == 0:
            part_path.replace(local_path)
        else:
            failed.append(remote_path)
    return failed


def run_self_test():
    """Check the file selection on a small fake listing."""
    listing = [
        "osfstorage\\raw_data/Demographics.csv",
        "osfstorage\\raw_data/Participant01/experiment_data.csv",
        "osfstorage\\raw_data/Participant01/CollectedData_2021-07-29_1.fif",
        "osfstorage\\raw_data/Participant01/001_test.psydat",
        "osfstorage\\raw_data/Participant01/001_test.log",
        "osfstorage\\raw_data/Participant01/001_test.csv",
        "osfstorage\\raw_data/Participant18/experiment_data.csv",
        "osfstorage\\raw_data/Participant09/009_test.log",
        "osfstorage\\raw_data/Participant49/experiment_data.csv",
    ]
    selected = select_files(listing)
    local_paths = sorted(path.as_posix() for _, path in selected)
    assert len(selected) == 5, local_paths
    assert any("Participant19/experiment_data.csv" in path for path in local_paths)
    assert not any("Participant49" in path or "Participant18" in path for path in local_paths)
    assert "Participant09" in participants_without_gaze_file(selected)
    print("self-check passed")


def main():
    """Parse arguments, list the OSF project and download the selected files."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run the self-check and exit")
    args = parser.parse_args()
    if args.test:
        run_self_test()
        return

    selected = select_files(list_osf_files())
    print(f"{len(selected)} files selected for {len(PARTICIPANTS)} participants")
    for folder in participants_without_gaze_file(selected):
        print(f"WARNING: {folder} has no experiment_data.csv on OSF")
    failed = download_all(selected)
    print(f"done, {len(failed)} failed")
    for remote_path in failed:
        print(f"FAILED: {remote_path}")


if __name__ == "__main__":
    main()
