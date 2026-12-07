"""Gaze jitter while staring at one fixed point.

Needs no reference video, so it compares native recordings from different
cameras/resolutions.
"""

import statistics
import sys

import numpy as np
import run


def main():
    """Print one markdown table row of jitter statistics per video in argv."""
    landmarker, l2cs_pipeline = run.make_landmarker(), run.load_l2cs()
    print("| video | frames | face det. | jitter mean (deg) | median | p95 | iris px |")
    print("|---|---|---|---|---|---|---|")
    for path in sys.argv[1:]:
        rows, _ = run.process(path, 1, landmarker, l2cs_pipeline)
        gaze_angles = [(row["pitch_deg"], row["yaw_deg"]) for row in rows if row["l2cs_detected"]]
        if not gaze_angles:
            print(f"| {path} | {len(rows)} | 0% | - | - | - | - |")
            continue
        # Deviation from the median gaze direction = jitter during a steady fixation
        median_gaze = (
            statistics.median(pitch for pitch, _ in gaze_angles),
            statistics.median(yaw for _, yaw in gaze_angles),
        )
        jitter = np.array([run.angular_error_deg(angles, median_gaze) for angles in gaze_angles])
        iris_sizes = [row["iris_px"] for row in rows if row["mp_detected"]]
        print(
            f"| {path} | {len(rows)} | {len(gaze_angles) / len(rows):.0%} | {jitter.mean():.2f} "
            f"| {np.median(jitter):.2f} | {np.percentile(jitter, 95):.2f} | {np.mean(iris_sizes):.1f} |"
        )


if __name__ == "__main__":
    main()
