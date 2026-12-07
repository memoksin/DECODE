"""DEC-45: effect of webcam resolution (1080p/720p/480p) on gaze estimation."""

import csv
import subprocess
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import torch
from safetensors.torch import load_file

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
L2CS_W = MODELS / "l2cs_gaze360_resnet50.safetensors"
FACE_TASK = MODELS / "face_landmarker.task"
MAX_SECONDS = 600  # if estimated CPU time exceeds this, use every 2nd frame

CSV_COLUMNS = [
    "resolution",
    "frame",
    "mp_detected",
    "iod_px",
    "iris_px",
    "l2cs_detected",
    "pitch_deg",
    "yaw_deg",
    "ang_err_vs_1080p_deg",
]


def reencode(source, output, video_filter=None):
    """Re-encode a video with ffmpeg (H.264, crf 18, no audio), optionally with a -vf filter."""
    filter_args = ["-vf", video_filter] if video_filter else []
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source)]
        + filter_args
        + ["-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(output)],
        check=True,
    )


def make_versions(src: Path):
    """Re-encode the 1080p video to 720p and 480p. Return {name: path}."""
    videos = {"1080p": src}
    for height in (720, 480):
        out = src.parent / f"{src.stem.replace('1080p', '')}{height}p.mp4"
        if out == src:
            out = src.parent / f"{src.stem}-{height}p.mp4"
        reencode(src, out, f"scale=-2:{height}")
        videos[f"{height}p"] = out
    return videos


def load_l2cs():
    """Build the L2CS-Net pipeline (ResNet50, Gaze360) from the safetensors weights."""
    from face_detection import RetinaFace
    from l2cs import Pipeline
    from l2cs.utils import getArch

    device = torch.device("cpu")
    state_dict = load_file(str(L2CS_W))
    model = getArch("ResNet50", 90)
    load_result = model.load_state_dict(state_dict, strict=False)
    print(
        "L2CS load_state_dict missing:",
        load_result.missing_keys,
        "unexpected:",
        load_result.unexpected_keys,
    )
    if load_result.missing_keys or load_result.unexpected_keys:
        sys.exit("FAIL: weight keys mismatch")
    model.eval()
    # Pipeline.__init__ only supports torch.load of pickles; build it without that.
    pipeline = Pipeline.__new__(Pipeline)
    pipeline.weights = L2CS_W
    pipeline.include_detector = True
    pipeline.device = device
    pipeline.confidence_threshold = 0.5
    pipeline.model = model.to(device)
    pipeline.detector = RetinaFace()
    pipeline.softmax = torch.nn.Softmax(dim=1)
    pipeline.idx_tensor = torch.arange(90, dtype=torch.float32)
    return pipeline


def make_landmarker():
    """Create the MediaPipe face landmarker (one face, image mode)."""
    from mediapipe.tasks import python as mediapipe_python
    from mediapipe.tasks.python import vision

    options = vision.FaceLandmarkerOptions(
        base_options=mediapipe_python.BaseOptions(model_asset_path=str(FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
    )
    return vision.FaceLandmarker.create_from_options(options)


def mp_measure(landmarker, frame):
    """Return (inter-ocular distance, mean iris diameter) in pixels, or None if no face."""
    height, width = frame.shape[:2]
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame))
    if not result.face_landmarks:
        return None
    points = np.array([[point.x * width, point.y * height] for point in result.face_landmarks[0]])
    # Landmarks 468/473 are the iris centres; 469-472 and 474-477 are the iris edges.
    inter_ocular = np.linalg.norm(points[468] - points[473])
    left_iris = (np.linalg.norm(points[469] - points[471]) + np.linalg.norm(points[470] - points[472])) / 2
    right_iris = (np.linalg.norm(points[474] - points[476]) + np.linalg.norm(points[475] - points[477])) / 2
    return inter_ocular, np.mean([left_iris, right_iris])


def l2cs_measure(pipe, frame):
    """Return (pitch, yaw) in degrees of the largest face, or None if no face."""
    result = pipe.step(frame)
    if len(result.pitch) == 0:
        return None
    boxes = result.bboxes
    box_areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    largest = int(np.argmax(box_areas))
    return float(np.degrees(result.pitch[largest])), float(np.degrees(result.yaw[largest]))


def gaze_vector(pitch_deg, yaw_deg):
    """Convert pitch/yaw in degrees to a 3D unit gaze vector (L2CS convention)."""
    pitch, yaw = np.radians(pitch_deg), np.radians(yaw_deg)
    return np.array([-np.cos(pitch) * np.sin(yaw), -np.sin(pitch), -np.cos(pitch) * np.cos(yaw)])


def angular_error_deg(angles_a, angles_b):
    """Angle in degrees between two (pitch, yaw) gaze directions."""
    vector_a, vector_b = gaze_vector(*angles_a), gaze_vector(*angles_b)
    return float(np.degrees(np.arccos(np.clip(vector_a @ vector_b, -1, 1))))


def process(path, stride, landmarker, pipe):
    """Measure every `stride`-th frame. Return (rows, processed frames per second)."""
    capture = cv2.VideoCapture(str(path))
    rows, processing_seconds, frame_index = [], 0.0, 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index % stride == 0:
            started = time.perf_counter()
            face = mp_measure(landmarker, frame)
            gaze = l2cs_measure(pipe, frame)
            processing_seconds += time.perf_counter() - started
            rows.append(
                {
                    "frame": frame_index,
                    "mp_detected": int(face is not None),
                    "iod_px": face[0] if face else "",
                    "iris_px": face[1] if face else "",
                    "l2cs_detected": int(gaze is not None),
                    "pitch_deg": gaze[0] if gaze else "",
                    "yaw_deg": gaze[1] if gaze else "",
                }
            )
        frame_index += 1
    capture.release()
    return rows, len(rows) / processing_seconds


def choose_stride(src, landmarker, pipe):
    """Time the first 10 frames and return 2 if the full run would be too slow, else 1."""
    capture = cv2.VideoCapture(str(src))
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    probe_frames = [capture.read()[1] for _ in range(10)]
    capture.release()
    started = time.perf_counter()
    for frame in probe_frames:
        mp_measure(landmarker, frame)
        l2cs_measure(pipe, frame)
    seconds_per_frame = (time.perf_counter() - started) / len(probe_frames)
    # 720p and 480p cost 0.44x and 0.19x of 1080p (measured earlier).
    estimated_seconds = seconds_per_frame * frame_count * (1 + 0.44 + 0.19)
    stride = 2 if estimated_seconds > MAX_SECONDS else 1
    print(
        f"{frame_count} frames, {seconds_per_frame:.2f}s/frame at 1080p, "
        f"estimated {estimated_seconds / 60:.1f} min for all -> processing every {stride} frame(s)"
    )
    return stride


def write_results(results, out):
    """Write one CSV row per measured frame. Return {resolution: [angular errors vs 1080p]}."""
    reference = {row["frame"]: row for row in results["1080p"] if row["l2cs_detected"]}
    errors = {}
    with open(out, "w", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(CSV_COLUMNS)
        for name, rows in results.items():
            errors[name] = []
            for row in rows:
                error = ""
                if row["l2cs_detected"] and row["frame"] in reference:
                    reference_row = reference[row["frame"]]
                    error = angular_error_deg(
                        (row["pitch_deg"], row["yaw_deg"]),
                        (reference_row["pitch_deg"], reference_row["yaw_deg"]),
                    )
                    errors[name].append(error)
                writer.writerow(
                    [name, row["frame"], row["mp_detected"], row["iod_px"], row["iris_px"]]
                    + [row["l2cs_detected"], row["pitch_deg"], row["yaw_deg"], error]
                )
    return errors


def print_summary(results, errors, speed):
    """Print the markdown summary table, one row per resolution."""
    print(
        "| res | MP det. rate | L2CS det. rate | err mean (deg) | err median | err p95 | n err "
        "| iris px | inter-ocular px | fps |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, rows in results.items():
        frame_count = len(rows)
        mp_rate = sum(row["mp_detected"] for row in rows) / frame_count
        l2cs_rate = sum(row["l2cs_detected"] for row in rows) / frame_count
        iris = np.mean([row["iris_px"] for row in rows if row["mp_detected"]])
        inter_ocular = np.mean([row["iod_px"] for row in rows if row["mp_detected"]])
        angular_errors = np.array(errors[name])
        if len(angular_errors):
            error_stats = (
                f"{angular_errors.mean():.2f} | {np.median(angular_errors):.2f} "
                f"| {np.percentile(angular_errors, 95):.2f}"
            )
        else:
            error_stats = "- | - | -"
        print(
            f"| {name} | {mp_rate:.1%} | {l2cs_rate:.1%} | {error_stats} | {len(angular_errors)} "
            f"| {iris:.1f} | {inter_ocular:.1f} | {speed[name]:.2f} |"
        )


def main():
    """Run both models on all resolutions, write results.csv, print the summary."""
    src = Path(sys.argv[1]).resolve()
    videos = make_versions(src)
    landmarker, pipe = make_landmarker(), load_l2cs()
    stride = choose_stride(src, landmarker, pipe)

    results, speed = {}, {}
    for name, path in videos.items():
        print("processing", name, flush=True)
        results[name], speed[name] = process(path, stride, landmarker, pipe)

    out = HERE / "results.csv"
    errors = write_results(results, out)
    print(f"\nFrames per resolution: {len(results['1080p'])} (stride {stride}); results in {out.name}\n")
    print_summary(results, errors, speed)


if __name__ == "__main__":
    main()
