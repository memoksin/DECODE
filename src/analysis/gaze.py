"""L2CS-Net gaze: model loader, one-frame measurement and per-frame gaze of a video.

Weights are read from models/ next to this file; older local installs keep them in
experiments/dec-45/models, which is used when the file is not in models/.
torch, cv2 and l2cs are imported inside the functions, so importing this module needs numpy only.
"""

import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
L2CS_FILE = "l2cs_gaze360_resnet50.safetensors"
LEGACY_MODELS = HERE.parents[1] / "experiments" / "dec-45" / "models"


def weights_path(file_name):
    """Path of a weight file: models/ first, then the legacy folder if only that one has it."""
    local = HERE / "models" / file_name
    legacy = LEGACY_MODELS / file_name
    return legacy if not local.exists() and legacy.exists() else local


L2CS_W = weights_path(L2CS_FILE)


def load_l2cs():
    """Build the L2CS-Net pipeline (ResNet50, Gaze360) from the safetensors weights."""
    import torch
    from face_detection import RetinaFace
    from l2cs import Pipeline
    from l2cs.utils import getArch
    from safetensors.torch import load_file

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


def l2cs_measure(pipe, frame):
    """Return (pitch, yaw) in degrees of the largest face, or None if no face."""
    result = pipe.step(frame)
    if len(result.pitch) == 0:
        return None
    boxes = result.bboxes
    box_areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    largest = int(np.argmax(box_areas))
    return float(np.degrees(result.pitch[largest])), float(np.degrees(result.yaw[largest]))


def keep_all(_time_ms):
    """Default frame filter for gaze_of: keep every frame."""
    return True


def gaze_of(video, keep=keep_all, step=1):
    """L2CS pitch/yaw per frame, for frames where `keep(time_ms)` is true.

    Returns:
        rows with t_ms, yaw, pitch ('' when no face), and an info dict.
    """
    import cv2

    pipe = load_l2cs()
    cap = cv2.VideoCapture(str(video))
    rows, frames_read, first_time_ms, frames_used, l2cs_seconds = [], 0, None, 0, 0.0
    while True:
        frame_ok, frame = cap.read()
        if not frame_ok:
            break
        frame_time_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
        if first_time_ms is None:
            first_time_ms = frame_time_ms
        time_ms = frame_time_ms - first_time_ms
        frames_read += 1
        if (frames_read - 1) % step or not keep(time_ms):
            continue
        started = time.perf_counter()
        try:
            pitch_yaw = l2cs_measure(pipe, frame)
        except ValueError:  # RetinaFace found no face (np.stack of [] in Pipeline.step)
            pitch_yaw = None
        l2cs_seconds += time.perf_counter() - started
        frames_used += 1
        rows.append(
            {
                "t_ms": round(time_ms, 1),
                "yaw": pitch_yaw[1] if pitch_yaw else "",
                "pitch": pitch_yaw[0] if pitch_yaw else "",
            }
        )
    cap.release()
    if frames_read == 0:
        sys.exit(f"could not read any frame from {video}")
    return rows, {
        "frames_in_file": frames_read,
        "frames_analysed": frames_used,
        "ms_per_frame_l2cs": round(1000 * l2cs_seconds / max(frames_used, 1), 1),
    }
