"""DEC-39 pilot: gaze accuracy of MediaPipe vs L2CS-Net on known screen points.

Each model's output is mapped to screen pixels with a regression fitted on the
9 calibration points only, then the error is measured on the 8 evaluation points.

  analyze.py rec/pilot-X.webm [--diag-in 15.6]   run both models, then evaluate
  analyze.py rec/pilot-X.webm --reuse            evaluate cached features only
  analyze.py --test                              self-check of the maths (numpy only)

The JSON written by pilot.html must sit next to the webm with the same stem.
Models and weights come from experiments/dec-45 (see its README); run with its env:
  uv run --project ../dec-45 --python 3.12 python analyze.py rec/pilot-X.webm --diag-in 15.6
"""

import argparse
import csv
import io
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEC45 = HERE.parent / "dec-45"
RIDGE = 1e-3  # on standardised features
MODELS = ("mediapipe", "l2cs")
# Features per model, used by fit(). First two get a cross term.
FEATS = {
    "mediapipe": ["mp_eye_u", "mp_eye_v", "mp_head_yaw", "mp_head_pitch"],
    "l2cs": ["l2cs_yaw", "l2cs_pitch"],
}
BLINK_RATIO = 0.6  # eye opening below 60 % of the recording's median = blink / half-closed
MIN_CALIB_POINTS = 6  # fewer distinct calibration points with a face: no fit
TABLE_COLUMNS = 11
BLANK_CELLS = " - |" * 8

# Row sets reported per model: (label, "set" column value, round or None, drop blinks).
SET_SPECS = (
    ("calib (fit)", "calib", None, False),
    ("eval", "eval", None, False),
    ("eval round 1", "eval", 1, False),
    ("eval round 2", "eval", 2, False),
)
NO_BLINK_SPEC = ("eval, no blink", "eval", None, True)


# ---------- maths (numpy only) ----------


def design(features):
    """Build the design matrix: bias, linear, squared and one cross term of the first two.

    Args:
        features: array (n, k), already standardised.
    """
    n_features = features.shape[1]
    columns = [np.ones(len(features))]
    columns += [features[:, j] for j in range(n_features)]
    columns += [features[:, j] ** 2 for j in range(n_features)]
    columns.append(features[:, 0] * features[:, 1])
    return np.column_stack(columns)


def fit(features, screen_points, lam=RIDGE):
    """Fit a ridge regression from features to screen pixels.

    Returns a function that maps new features (n, k) to predicted pixels (n, 2).
    """
    mean = features.mean(0)
    spread = features.std(0)
    spread[spread == 0] = 1  # constant feature: avoid dividing by zero
    matrix = design((features - mean) / spread)
    gram = matrix.T @ matrix + lam * len(matrix) * np.eye(matrix.shape[1])
    weights = np.linalg.solve(gram, matrix.T @ screen_points)

    def predict(new_features):
        """Predict screen pixels for new features."""
        return design((new_features - mean) / spread) @ weights

    return predict


def rays_from_eye(points, px_per_cm, dist_cm, center):
    """Turn screen pixels into 3D rays from an eye that sits on the screen-centre normal."""
    offset_cm = (points - center) / px_per_cm
    return np.column_stack([offset_cm, np.full(len(offset_cm), dist_cm)])


def px_to_deg(pred, target, px_per_cm, dist_cm, center):
    """Angle in degrees between eye->target and eye->pred."""
    pred_rays = rays_from_eye(pred, px_per_cm, dist_cm, center)
    target_rays = rays_from_eye(target, px_per_cm, dist_cm, center)
    dots = (pred_rays * target_rays).sum(1)
    cosine = dots / np.linalg.norm(pred_rays, axis=1) / np.linalg.norm(target_rays, axis=1)
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


def stats(errors):
    """Format 'mean | median | p95' of an error list for a markdown table."""
    errors = np.asarray(errors, float)
    if not len(errors):
        return "- | - | -"
    return f"{errors.mean():.1f} | {np.median(errors):.1f} | {np.percentile(errors, 95):.1f}"


def viewport(meta):
    """Page size (CSS px) while the dots were shown.

    pilot.html v1 read inner_w/h only after leaving fullscreen, so take it from
    the dots themselves (x_css = fx * innerWidth at show time).
    """
    events = [event for event in meta.get("events", []) if event["fx"] and event["fy"]]
    if events:
        width = round(float(np.median([event["x_css"] / event["fx"] for event in events])))
        height = round(float(np.median([event["y_css"] / event["fy"] for event in events])))
        return width, height
    screen = meta["screen"]
    return screen.get("view_w", screen["inner_w"]), screen.get("view_h", screen["inner_h"])


# ---------- evaluation ----------


def has_value(value):
    """True if a CSV/feature cell holds a value (not '' and not None)."""
    return value not in ("", None)


def blink_flags(rows):
    """Map t_ms -> True for frames where MediaPipe saw the eyes (nearly) closed.

    Returns None if there is no eye-opening column.
    """
    openings = [float(row["mp_eye_open"]) for row in rows if has_value(row.get("mp_eye_open"))]
    if not openings:
        return None
    threshold = BLINK_RATIO * float(np.median(openings))
    flags = {}
    for row in rows:
        is_open_known = has_value(row.get("mp_eye_open"))
        flags[row["t_ms"]] = is_open_known and float(row["mp_eye_open"]) < threshold
    return flags


def pixels_per_cm(meta, diag_in):
    """Physical pixel density from the screen diagonal; None without --diag-in."""
    if not diag_in:
        return None
    pixel_ratio = meta["screen"]["device_pixel_ratio"]
    # physical width from diagonal and the screen's own pixel aspect
    width = meta["screen"]["width"] * pixel_ratio
    height = meta["screen"]["height"] * pixel_ratio
    return math.hypot(width, height) / (diag_in * 2.54)


def row_features(row, columns):
    """The given feature columns of one row as a list of floats."""
    return [float(row[column]) for column in columns]


def feature_matrix(rows, columns):
    """Stack the given feature columns of each row into an (n, k) float array."""
    return np.array([row_features(row, columns) for row in rows])


def target_matrix(rows):
    """Stack the shown-point pixel positions of each row into an (n, 2) float array."""
    return np.array([[float(row["x_px"]), float(row["y_px"])] for row in rows])


def row_in_spec(row, spec, blink):
    """True if a row belongs to a SET_SPECS entry."""
    _, set_name, round_no, drop_blinks = spec
    if row["set"] != set_name:
        return False
    if round_no is not None and int(row["round"]) != round_no:
        return False
    return not (drop_blinks and blink[row["t_ms"]])


def per_point_medians(rows, predictions):
    """Median prediction and shown position for every (round, set, idx) point."""
    predicted = {}
    shown = {}
    for row, prediction in zip(rows, predictions, strict=True):
        key = (row["round"], row["set"], row["idx"])
        predicted.setdefault(key, []).append(prediction)
        shown[key] = (float(row["x_px"]), float(row["y_px"]))
    keys = list(predicted)
    median_predictions = np.array([np.median(predicted[key], 0) for key in keys])
    shown_points = np.array([shown[key] for key in keys])
    return median_predictions, shown_points


def error_table_row(model, spec, rows, usable, predict, blink, scale):
    """One markdown table row: errors of one model on one row set.

    Args:
        model: "mediapipe" or "l2cs".
        spec: entry of SET_SPECS (or NO_BLINK_SPEC).
        rows: all per-frame rows.
        blink: result of blink_flags().
        usable: rows of this model that have all its features.
        predict: function from fit().
        scale: (px_per_cm, distance_cm, screen_center), or None when degrees are unknown.
    """
    name = spec[0]
    selected = [row for row in usable if row_in_spec(row, spec, blink)]
    n_all = sum(1 for row in rows if row_in_spec(row, spec, blink))
    if not selected:
        return f"| {model} | {name} | 0 / {n_all} |{BLANK_CELLS}"
    predictions = predict(feature_matrix(selected, FEATS[model]))
    targets = target_matrix(selected)
    errors_px = np.linalg.norm(predictions - targets, axis=1)
    point_predictions, point_targets = per_point_medians(selected, predictions)
    point_errors_px = np.linalg.norm(point_predictions - point_targets, axis=1)
    if scale is None:
        errors_deg = []
        point_deg_text = "-"
    else:
        errors_deg = px_to_deg(predictions, targets, *scale)
        point_errors_deg = px_to_deg(point_predictions, point_targets, *scale)
        point_deg_text = f"{np.median(point_errors_deg):.1f}"
    return (
        f"| {model} | {name} | {len(selected)} / {n_all} | {stats(errors_px)} | {stats(errors_deg)} | "
        f"{np.median(point_errors_px):.1f} | {point_deg_text} |"
    )


def evaluate_model(model, rows, blink, scale):
    """Fit one model on its calibration rows and report every row set.

    Returns table lines and {(model, t_ms): predicted pixel} for the usable rows.
    """
    columns = FEATS[model]
    usable = [row for row in rows if all(has_value(row.get(column)) for column in columns)]
    calib = [row for row in usable if row["set"] == "calib"]
    if len({(row["round"], row["idx"]) for row in calib}) < MIN_CALIB_POINTS:
        line = f"| {model} | too few calibration points with a face | {len(usable)} / {len(rows)} |{BLANK_CELLS}"
        return [line], {}
    predict = fit(feature_matrix(calib, columns), target_matrix(calib))
    predictions = {}
    for row, point in zip(usable, predict(feature_matrix(usable, columns)), strict=True):
        predictions[(model, row["t_ms"])] = point
    specs = list(SET_SPECS)
    if blink is not None:
        specs.append(NO_BLINK_SPEC)
    lines = [error_table_row(model, spec, rows, usable, predict, blink, scale) for spec in specs]
    return lines, predictions


def evaluate(rows, meta, diag_in=None):
    """Evaluate both models on the per-frame rows.

    Args:
        rows: per-frame dicts with point info + features.
        meta: the pilot.html JSON.
        diag_in: screen diagonal in inches; None means no degrees.

    Returns markdown lines and per-frame predictions.
    """
    pixel_ratio = meta["screen"]["device_pixel_ratio"]
    view_w, view_h = viewport(meta)
    screen_w, screen_h = view_w * pixel_ratio, view_h * pixel_ratio
    blink = blink_flags(rows)
    center = np.array([screen_w / 2, screen_h / 2])
    dist = meta.get("distance_cm")
    ppcm = pixels_per_cm(meta, diag_in)
    scale = (ppcm, dist, center) if ppcm and dist else None

    density_text = f"{ppcm:.1f} px/cm" if ppcm else "no --diag-in: no degrees"
    out = [
        f"Screen {screen_w:.0f}×{screen_h:.0f} px (physical), distance {dist or 'not recorded'} cm, {density_text}",
        "",
    ]
    if blink is not None:
        n_blink = sum(blink.values())
        out += [
            (
                f"Blink / half-closed frames (MediaPipe eye opening < {BLINK_RATIO:.0%} of median): "
                f"{n_blink} of {len(rows)} ({n_blink / max(len(rows), 1):.1%}). "
                "'no blink' rows drop them from the error only; the fit is the same."
            ),
            "",
        ]
    header = (
        "| model | set | frames used / total | px mean | px median | px p95 | ° mean | ° median | ° p95 "
        "| per-point median px | per-point median ° |"
    )
    out += [header, "|" + "---|" * TABLE_COLUMNS]
    predictions = {}
    for model in MODELS:
        lines, model_predictions = evaluate_model(model, rows, blink, scale)
        out += lines
        predictions.update(model_predictions)
    return out, predictions


# ---------- video + models ----------


def load_meta(video):
    """Read the pilot.html JSON that sits next to the video.

    Only shown-point events (calib/eval, with fx/fy) stay in meta["events"]. The DEC-115 head-movement
    mode also logs instruction and look-away windows; they go to meta["screen_events"], so every reader
    of meta["events"] keeps working unchanged.
    """
    meta_path = video.with_suffix(".json")
    if not meta_path.exists():
        sys.exit(f"missing {meta_path.name} next to the video")
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    all_events = meta.get("events", [])
    meta["events"] = [event for event in all_events if "fx" in event]
    meta["screen_events"] = [event for event in all_events if "fx" not in event]
    return meta


def point_at(events, time_ms):
    """Return the shown-point event that is usable at time_ms, or None."""
    for event in events:
        if event["use_from_ms"] <= time_ms < event["offset_ms"]:
            return event
    return None


def load_dec45():
    """Import experiments/dec-45/run.py (model loaders and weights) and return the module."""
    sys.path.insert(0, str(DEC45))
    import run as dec45  # loads weights from experiments/dec-45/models

    return dec45


def make_models():
    """Load MediaPipe FaceLandmarker and L2CS (weights from experiments/dec-45).

    Returns (landmarker, l2cs pipeline, the dec-45 module).
    """
    dec45 = load_dec45()
    from mediapipe.tasks import python as mediapipe_python
    from mediapipe.tasks.python import vision

    options = vision.FaceLandmarkerOptions(
        base_options=mediapipe_python.BaseOptions(model_asset_path=str(dec45.FACE_TASK)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )
    return vision.FaceLandmarker.create_from_options(options), dec45.load_l2cs(), dec45


def eye_measures(points, outer, inner, top, bottom, iris):
    """Iris position and lid opening of one eye from landmark indices.

    Args:
        points: (n, 2) landmark pixels.
        outer: landmark index of the outer eye corner.
        inner: landmark index of the inner eye corner.
        top: landmark index of the upper lid centre.
        bottom: landmark index of the lower lid centre.
        iris: landmark index of the iris centre.

    Returns (u, v, opening): u runs along the eye 0..1, v is up/down vs the
    lid centre, opening is lid gap / eye width.
    """
    outer_corner, inner_corner = points[outer], points[inner]
    axis = inner_corner - outer_corner
    width = np.linalg.norm(axis)
    axis = axis / width
    normal = np.array([-axis[1], axis[0]])
    iris_rel = points[iris] - outer_corner
    lid_center = (points[top] + points[bottom]) / 2 - outer_corner
    opening = np.linalg.norm(points[top] - points[bottom]) / width
    return iris_rel @ axis / width, (iris_rel - lid_center) @ normal / width, opening


def mp_features(landmarker, frame, cv2, mp):
    """MediaPipe eye and head features of one BGR frame; None if no face."""
    height, width = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.face_landmarks:
        return None
    points = np.array([[landmark.x * width, landmark.y * height] for landmark in result.face_landmarks[0]])
    # left eye: 33 outer, 133 inner, 159 top, 145 bottom, 468 iris; right: 263, 362, 386, 374, 473
    u_left, v_left, open_left = eye_measures(points, 33, 133, 159, 145, 468)
    u_right, v_right, open_right = eye_measures(points, 263, 362, 386, 374, 473)
    rotation = np.array(result.facial_transformation_matrixes[0])[:3, :3]
    yaw = math.degrees(math.atan2(rotation[0, 2], rotation[2, 2]))
    pitch = math.degrees(math.asin(-np.clip(rotation[1, 2], -1, 1)))
    # mirror the right eye's u so both grow in the same screen direction
    return {
        "mp_eye_u": (u_left + (1 - u_right)) / 2,
        "mp_eye_v": (v_left + v_right) / 2,
        "mp_head_yaw": yaw,
        "mp_head_pitch": pitch,
        "mp_eye_open": (open_left + open_right) / 2,
    }


def l2cs_angles(dec45, pipe, frame):
    """L2CS (pitch, yaw) of one frame; None if no face."""
    try:
        return dec45.l2cs_measure(pipe, frame)
    except ValueError:  # l2cs Pipeline.step crashes (np.stack of []) when RetinaFace finds no face
        return None


def frame_row(rel_ms, event, frame, mp_values, l2cs_values, pixel_ratio):
    """Build one features-CSV row; missing model output becomes empty cells."""
    row = {
        "t_ms": round(rel_ms, 1),
        "round": event["round"],
        "set": event["set"],
        "idx": event["idx"],
        "x_px": round(event["x_css"] * pixel_ratio, 1),
        "y_px": round(event["y_css"] * pixel_ratio, 1),
        "frame_w": frame.shape[1],
        "frame_h": frame.shape[0],
    }
    empty_mp = {name: "" for name in FEATS["mediapipe"] + ["mp_eye_open"]}
    row.update(mp_values or empty_mp)
    if l2cs_values:
        row.update(l2cs_pitch=l2cs_values[0], l2cs_yaw=l2cs_values[1])
    else:
        row.update(l2cs_pitch="", l2cs_yaw="")
    return row


def real_fps(n_frames, first_ms, last_ms):
    """Frame rate measured from the file's timestamps; None if it cannot be told."""
    if n_frames > 1 and last_ms > first_ms:
        return round((n_frames - 1) / ((last_ms - first_ms) / 1000), 2)
    return None


def face_rate(rows, column, n_rows):
    """Share of rows where the given feature column is filled."""
    return round(sum(row[column] != "" for row in rows) / n_rows, 3)


def extract(video, meta):
    """Run both models on every usable frame of the video.

    Returns (rows for the features CSV, info dict with timing and face rates).
    """
    import cv2
    import mediapipe as mp

    landmarker, l2cs_pipe, dec45 = make_models()
    pixel_ratio = meta["screen"]["device_pixel_ratio"]
    capture = cv2.VideoCapture(str(video))
    rows = []
    mediapipe_seconds = 0.0
    l2cs_seconds = 0.0
    n_frames = 0
    first_ms = None
    last_ms = None
    while True:
        has_frame, frame = capture.read()
        if not has_frame:
            break
        frame_ms = capture.get(cv2.CAP_PROP_POS_MSEC)
        if first_ms is None:
            first_ms = frame_ms
        last_ms = frame_ms
        n_frames += 1
        event = point_at(meta["events"], frame_ms - first_ms)
        if event is None:
            continue
        started = time.perf_counter()
        mp_values = mp_features(landmarker, frame, cv2, mp)
        mediapipe_seconds += time.perf_counter() - started
        started = time.perf_counter()
        l2cs_values = l2cs_angles(dec45, l2cs_pipe, frame)
        l2cs_seconds += time.perf_counter() - started
        rows.append(frame_row(frame_ms - first_ms, event, frame, mp_values, l2cs_values, pixel_ratio))
    capture.release()
    n_rows = max(len(rows), 1)
    info = {
        "frames_in_file": n_frames,
        "frames_analysed": len(rows),
        "real_fps": real_fps(n_frames, first_ms, last_ms),
        "ms_per_frame_mediapipe": round(1000 * mediapipe_seconds / n_rows, 1),
        "ms_per_frame_l2cs": round(1000 * l2cs_seconds / n_rows, 1),
        "mp_face_rate": face_rate(rows, "mp_eye_u", n_rows),
        "l2cs_face_rate": face_rate(rows, "l2cs_yaw", n_rows),
    }
    return rows, info


def write_csv(path, rows):
    """Write the per-frame rows as the features CSV."""
    keys = ["t_ms", "round", "set", "idx", "x_px", "y_px", "frame_w", "frame_h"]
    keys += FEATS["mediapipe"] + ["mp_eye_open", "l2cs_pitch", "l2cs_yaw"]
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    """Read the features CSV back; t_ms becomes a float, other cells stay text."""
    with open(path, encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["t_ms"] = float(row["t_ms"])
    return rows


# ---------- self-check ----------


def grid_fractions(levels):
    """Screen fractions (x, y) on a grid of the given levels, row by row."""
    points = []
    for y in levels:
        for x in levels:
            points.append((x, y))
    return points


def synthetic_rows(rng, screen_w, screen_h):
    """Fake recording with the same schedule as pilot.html: smooth gaze, 6 % blinks."""
    calib = grid_fractions((0.1, 0.5, 0.9))
    evalp = [(0.3, 0.3), (0.7, 0.3), (0.3, 0.7), (0.7, 0.7), (0.5, 0.25), (0.5, 0.75), (0.25, 0.5), (0.75, 0.5)]
    rows = []
    time_ms = 0.0
    for round_no in (1, 2):
        for set_name, points in (("calib", calib), ("eval", evalp)):
            for idx, (frac_x, frac_y) in enumerate(points):
                for _ in range(45):
                    yaw = 25 * (frac_x - 0.5) + 2 * (frac_x - 0.5) ** 2 + rng.normal(0, 0.3)  # slightly non-linear
                    pitch = -15 * (frac_y - 0.5) + rng.normal(0, 0.3)
                    eye_u = 0.5 + 0.2 * (frac_x - 0.5) + rng.normal(0, 0.003)
                    eye_v = 0.1 * (frac_y - 0.5) + rng.normal(0, 0.003)
                    is_blink = len(rows) % 50 < 3
                    rows.append(
                        {
                            "t_ms": time_ms,
                            "round": round_no,
                            "set": set_name,
                            "idx": idx,
                            "x_px": frac_x * screen_w,
                            "y_px": frac_y * screen_h,
                            "mp_eye_u": eye_u,
                            "mp_eye_v": eye_v,
                            "mp_head_yaw": rng.normal(0, 1),
                            "mp_head_pitch": rng.normal(0, 1),
                            "mp_eye_open": 0.05 if is_blink else 0.3 + rng.normal(0, 0.02),
                            "l2cs_yaw": yaw,
                            "l2cs_pitch": pitch,
                        }
                    )
                    time_ms += 33.3
    return rows


def check_eval_error(rows, predictions):
    """Both models must recover the synthetic gaze to within a loose pixel bound."""
    eval_rows = [row for row in rows if row["set"] == "eval"]
    for model in MODELS:
        errors = []
        for row in eval_rows:
            shown = [row["x_px"], row["y_px"]]
            errors.append(np.hypot(*(predictions[(model, row["t_ms"])] - shown)))
        median_error = float(np.median(errors))
        # noise 0.3 deg ~ 15-20 px on this screen; a broken fit gives hundreds
        assert median_error < 80, (model, median_error)
        print(f"ok {model}: eval median {median_error:.1f} px")


def check_load_meta_split():
    """load_meta keeps only shown-point events in "events" (DEC-115 instruction windows go aside)."""
    import tempfile

    events = [
        {"set": "calib", "fx": 0.1, "fy": 0.1, "use_from_ms": 500, "offset_ms": 2000},
        {"set": "instr", "move": "closer", "onset_ms": 2000, "offset_ms": 6000},
        {"set": "away", "move": "away-left", "onset_ms": 6000, "offset_ms": 14000},
    ]
    with tempfile.TemporaryDirectory() as folder:
        video = Path(folder) / "pilot-test.webm"
        video.with_suffix(".json").write_text(json.dumps({"events": events}), encoding="utf-8")
        meta = load_meta(video)
    assert [event["set"] for event in meta["events"]] == ["calib"], meta["events"]
    assert [event["set"] for event in meta["screen_events"]] == ["instr", "away"]
    assert point_at(meta["events"], 3000) is None


def selftest():
    """Check the maths on synthetic data: fit quality, held-out eval, blinks, missing faces."""
    rng = np.random.default_rng(39)
    check_load_meta_split()
    # px_to_deg: 1 cm off-centre at 60 cm, 40 px/cm -> atan(1/60) = 0.955 deg
    angle = px_to_deg(np.array([[1040.0, 500.0]]), np.array([[1000.0, 500.0]]), 40, 60, np.array([1000.0, 500.0]))
    assert abs(angle[0] - math.degrees(math.atan(1 / 60))) < 1e-6, angle
    rows = synthetic_rows(rng, 1920, 1080)
    meta = {
        "distance_cm": 60,
        "screen": {"device_pixel_ratio": 1.25, "inner_w": 1536, "inner_h": 864, "width": 1536, "height": 864},
    }
    lines, predictions = evaluate(rows, meta, diag_in=15.6)
    print("\n".join(lines))
    check_eval_error(rows, predictions)
    assert all(line.count("|") == 12 for line in lines if line.startswith("| ")), "table columns"
    # held-out check: moving eval targets must not change the calibration fit
    calib_lines = [line for line in lines if "calib (fit)" in line]
    moved = [dict(row, x_px=row["x_px"] + 500) if row["set"] == "eval" else row for row in rows]
    moved_lines, _ = evaluate(moved, meta, diag_in=15.6)
    assert calib_lines == [line for line in moved_lines if "calib (fit)" in line], "eval points leaked into the fit"
    print("ok: eval points are held out")
    flags = blink_flags(rows)
    assert abs(sum(flags.values()) / len(rows) - 0.06) < 0.01, sum(flags.values())
    assert any("eval, no blink" in line for line in lines) and any("Blink / half-closed" in line for line in lines)
    dot = {"fx": 0.1, "fy": 0.1, "x_css": 153.6, "y_css": 86.4}
    assert viewport({"screen": meta["screen"], "events": [dot]}) == (1536, 864)
    print("ok: blinks flagged, viewport from dots")
    # no face in any frame for one model must not crash
    for row in rows:
        row["mp_eye_u"] = ""
    lines, _ = evaluate(rows, meta, diag_in=15.6)
    assert any("too few calibration" in line for line in lines)
    print("ok: missing face handled\nall self-checks passed")


# ---------- command line ----------


def parse_args():
    """Parse the command line (see the module docstring for usage)."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument(
        "--diag-in", type=float, help="screen diagonal in inches, for degrees (HP ProBook 450 G10: 15.6)"
    )
    parser.add_argument("--reuse", action="store_true", help="use the cached features CSV, do not run the models")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if not args.test and not args.video:
        parser.error("video path required")
    return args


def report_header(video, meta, info):
    """Markdown header lines: recording details, face rates, timing."""
    camera_settings = meta["camera"]["settings"]
    recorded = (
        f"Recorded {meta.get('wall_start')} by {meta.get('who') or 'not recorded'}; camera {meta['camera']['label']}, "
        f"requested 1920×1080, got {camera_settings.get('width')}×{camera_settings.get('height')}; "
        f"real fps {info['real_fps']}; "
        f"glasses {meta.get('glasses') or '-'}, light {meta.get('light') or '-'}"
    )
    if meta.get("aborted"):
        recorded += f"; ABORTED: {meta['aborted']}"
    return [
        f"# DEC-39 pilot: {video.name}",
        "",
        recorded,
        "",
        (
            f"Face found: MediaPipe {info['mp_face_rate']:.0%}, L2CS {info['l2cs_face_rate']:.0%} "
            f"of {info['frames_analysed']} analysed frames ({info['frames_in_file']} in file)"
        ),
        "",
        (
            f"Time per frame (CPU, this machine): MediaPipe {info['ms_per_frame_mediapipe']} ms, "
            f"L2CS {info['ms_per_frame_l2cs']} ms"
        ),
        "",
    ]


def main():
    """Run the extraction (or reuse the cache), evaluate, and write the results markdown."""
    args = parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows console: ×, °
        sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        return selftest()
    video = args.video.resolve()
    meta = load_meta(video)
    features_path = video.with_name(video.stem + "-features.csv")
    info_path = video.with_name(video.stem + "-info.json")
    if args.reuse:
        rows = read_csv(features_path)
        info = json.loads(info_path.read_text(encoding="utf-8"))
    else:
        rows, info = extract(video, meta)
        write_csv(features_path, rows)
        info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    lines, _ = evaluate(rows, meta, args.diag_in)
    text = "\n".join(report_header(video, meta, info) + lines) + "\n"
    print(text)
    out = HERE / f"results-{video.stem}.md"
    out.write_text(text, encoding="utf-8")
    print(f"written {out.relative_to(HERE)} and {features_path.name}")


if __name__ == "__main__":
    main()
