"""Control for DEC-45: re-encode 1080p without scaling and compare it with the original 1080p gaze.

Usage: python control.py <dec-45 folder>
Separates the effect of re-encoding (crf 18) from the effect of scaling.
"""

import csv
import statistics
import subprocess
import sys
from pathlib import Path


def read_reference_gaze(results_csv):
    """Return {frame: (pitch_deg, yaw_deg)} of the 1080p rows that have a gaze."""
    reference = {}
    with open(results_csv, newline="") as results_file:
        for row in csv.DictReader(results_file):
            if row["resolution"] == "1080p" and row["pitch_deg"]:
                reference[int(row["frame"])] = (float(row["pitch_deg"]), float(row["yaw_deg"]))
    return reference


def main():
    """Re-encode the 1080p recording, run the pipeline on it, print the angular error."""
    experiment_dir = Path(sys.argv[1])
    sys.path.insert(0, str(experiment_dir))
    import run

    source = experiment_dir / "rec/me-1080p.mp4"
    reencoded = experiment_dir / "rec/me-1080p-reenc.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), "-an", "-c:v", "libx264", "-crf", "18"]
        + ["-pix_fmt", "yuv420p", str(reencoded)],
        check=True,
    )
    landmarker, l2cs_pipeline = run.make_landmarker(), run.load_l2cs()
    rows, _ = run.process(reencoded, 2, landmarker, l2cs_pipeline)
    reference = read_reference_gaze(experiment_dir / "results.csv")
    errors = sorted(
        run.ang_err((row["pitch_deg"], row["yaw_deg"]), reference[row["frame"]])
        for row in rows
        if row["l2cs_detected"] and row["frame"] in reference
    )
    p95 = errors[int(0.95 * len(errors))]
    print(
        f"CONTROL 1080p re-encoded (crf18, no scaling) vs 1080p: n={len(errors)} "
        f"mean {statistics.mean(errors):.2f} median {statistics.median(errors):.2f} p95 {p95:.2f} deg"
    )


if __name__ == "__main__":
    main()
