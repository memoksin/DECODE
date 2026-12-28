"""Time the two analysis steps behind PR-03 on this machine.

gaze: L2CS-Net (RetinaFace face detector + ResNet50 gaze model) per frame, on CPU or MPS.
sta:  STA-DS trending path on random AOI sequences, plus the per-Developer similarity step.

Usage:
    uv run --project experiments/dec-45 python experiments/dec-62/timing.py gaze VIDEO --device mps
    python3 experiments/dec-62/timing.py sta STA_DS_SCRIPT
    python3 experiments/dec-62/timing.py --test
"""

import argparse
import copy
import importlib.util
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEC45 = HERE.parent / "dec-45"
WARMUP_FRAMES = 5  # first MPS calls compile kernels; leave them out of the average
AOI_LETTERS = "ABCDEFGHI"  # 3x3 grid, row by row (DEC-66)


def summary_ms(seconds):
    """Return median and mean of a list of durations, in milliseconds."""
    return {
        "median_ms": round(1000 * statistics.median(seconds), 1),
        "mean_ms": round(1000 * statistics.mean(seconds), 1),
        "n": len(seconds),
    }


def load_pipeline(device_name):
    """Build the DEC-45 L2CS pipeline and move both networks to the chosen device."""
    import torch

    sys.path.insert(0, str(DEC45))
    import run as dec45

    pipe = dec45.load_l2cs()
    device = torch.device(device_name)
    pipe.device = device
    pipe.model = pipe.model.to(device)
    pipe.idx_tensor = pipe.idx_tensor.to(device)
    # RetinaFace only knows CPU or CUDA; its device and weights are moved by hand for MPS.
    pipe.detector.device = device
    pipe.detector.model = pipe.detector.model.to(device)
    return pipe


def time_gaze(video, device_name, max_frames):
    """Time the full L2CS step and the face detector alone on the first frames of a video."""
    import cv2

    pipe = load_pipeline(device_name)
    capture = cv2.VideoCapture(str(video))
    step_seconds, detector_seconds = [], []
    frame_index = 0
    while frame_index < max_frames + WARMUP_FRAMES:
        frame_ok, frame = capture.read()
        if not frame_ok:
            break
        started = time.perf_counter()
        pipe.detector(frame)
        detector_done = time.perf_counter()
        try:
            pipe.step(frame)
        except ValueError:  # no face in this frame (see dec-39/analyze.py)
            pass
        step_done = time.perf_counter()
        if frame_index >= WARMUP_FRAMES:
            detector_seconds.append(detector_done - started)
            step_seconds.append(step_done - detector_done)
        frame_index += 1
    capture.release()
    if not step_seconds:
        sys.exit(f"could not read enough frames from {video}")
    height, width = frame.shape[:2]
    return {
        "device": device_name,
        "video": Path(video).name,
        "size": f"{width}x{height}",
        "full_step": summary_ms(step_seconds),
        "detector_only": summary_ms(detector_seconds),
    }


def random_sequences(participants, length, seed):
    """Random AOI letter sequences, no letter repeated twice in a row (STA-DS merges those)."""
    generator = random.Random(seed)
    sequences = {}
    for number in range(participants):
        letters = [generator.choice(AOI_LETTERS)]
        while len(letters) < length:
            letter = generator.choice(AOI_LETTERS)
            if letter != letters[-1]:
                letters.append(letter)
        sequences[f"P{number + 1}"] = "".join(letters)
    return sequences


def sta_rows(sequences):
    """Lines of a STA-DS input file, same layout as dec-63/make_synthetic.py."""
    yield "\t".join(f"c{i}" for i in range(25))
    for participant, sequence in sequences.items():
        for letter in sequence:
            fields = ["0"] * 25
            fields[0] = participant
            fields[5] = "250"
            fields[6] = str(AOI_LETTERS.index(letter))
            yield "\t".join(fields)


def load_sta_module(script_path):
    """Import the upstream STA-DS script as a module (as dec-63/run_sta.py does)."""
    spec = importlib.util.spec_from_file_location("stads", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def time_sta_once(stads, participants, length, seed):
    """Time the trending path search (all tolerance levels) and one Developer's similarity step."""
    sequences_by_participant = random_sequences(participants, length, seed)
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as tsv_file:
        tsv_file.write("\n".join(sta_rows(sequences_by_participant)))
    sequences = stads.getPaths(tsv_file.name)
    strings = stads.getStringSequences(sequences)

    started = time.perf_counter()
    best_path, best_similarity = None, -1.0
    for percent in range(int(stads.minToleranceLevelForOptimisation * 100), 100):
        trending_path = stads.STA(copy.deepcopy(sequences), percent / 100)
        median_similarity = stads.computeSimilarity(strings, trending_path)[0]
        if median_similarity > best_similarity:
            best_path, best_similarity = trending_path, median_similarity
    trending_seconds = time.perf_counter() - started

    # At interview time only this runs: one Developer path against the novice and experienced paths.
    developer = random_sequences(1, length, seed + 1)["P1"]
    started = time.perf_counter()
    stads.computeSimilarity([developer], best_path)
    stads.computeSimilarity([developer], best_path)
    classify_seconds = time.perf_counter() - started
    Path(tsv_file.name).unlink()
    return {
        "participants": participants,
        "length": length,
        "trending_path_s": round(trending_seconds, 3),
        "classify_ms": round(1000 * classify_seconds, 2),
    }


def time_sta(script_path):
    """Run the STA timing over a small grid of group sizes and sequence lengths."""
    stads = load_sta_module(script_path)
    results = []
    for participants in (10, 20, 40):
        for length in (50, 200, 500):
            results.append(time_sta_once(stads, participants, length, seed=participants * 1000 + length))
    return results


def selftest():
    """Check the helpers that need no model or STA-DS script."""
    sequences = random_sequences(3, 40, seed=1)
    assert len(sequences) == 3
    for sequence in sequences.values():
        assert len(sequence) == 40
        assert set(sequence) <= set(AOI_LETTERS)
        assert all(sequence[i] != sequence[i + 1] for i in range(len(sequence) - 1))
    assert random_sequences(3, 40, seed=1) == sequences

    lines = list(sta_rows({"P1": "AC"}))
    assert len(lines) == 3
    assert all(len(line.split("\t")) == 25 for line in lines)
    assert lines[2].split("\t")[6] == "2"

    stats = summary_ms([0.1, 0.2, 0.3])
    assert stats == {"median_ms": 200.0, "mean_ms": 200.0, "n": 3}
    print("selftest ok")


def parse_args():
    """Command line: gaze VIDEO [--device] [--frames], or sta SCRIPT, or --test."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true", help="run the self-check and exit")
    commands = parser.add_subparsers(dest="command")
    gaze = commands.add_parser("gaze")
    gaze.add_argument("video", type=Path)
    gaze.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    gaze.add_argument("--frames", type=int, default=100)
    sta = commands.add_parser("sta")
    sta.add_argument("script", type=Path, help="sta-ds-custom-participantbased.py")
    return parser.parse_args()


def main():
    """Run the chosen timing and print one result per line."""
    args = parse_args()
    if args.test:
        selftest()
    elif args.command == "gaze":
        print(time_gaze(args.video, args.device, args.frames))
    elif args.command == "sta":
        for result in time_sta(args.script):
            print(result)
    else:
        sys.exit("give a command (gaze or sta) or --test")


if __name__ == "__main__":
    main()
