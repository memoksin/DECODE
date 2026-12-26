"""Render one gaze-nc test in the look of the first comparison video, without the L2CS side.

A line shows the error between the target and the estimated gaze. The radius of the gaze circle is the
median error of the same recording. No camera image is read or shown.
"""

import argparse
import subprocess
from functools import lru_cache
from pathlib import Path

import kkgaze
import kkscore
import numpy as np
import paired
import replay
import yaw

FPS = 30
CANVAS = (1920, 1080)
# The stage keeps the 1728 x 1084 shape of the recorded browser page.
STAGE_LEFT, STAGE_TOP, STAGE_WIDTH, STAGE_HEIGHT = 338, 145, 1243, 780
STAGE_RIGHT, STAGE_BOTTOM = STAGE_LEFT + STAGE_WIDTH, STAGE_TOP + STAGE_HEIGHT
FONT = "/System/Library/Fonts/SFNS.ttf"
BACKGROUND = "#091728"
STAGE_COLOR = "#f6f9fc"
GRID_COLOR = "#a9bccf"
LETTER_COLOR = "#8498aa"
WHITE = "#f3f8ff"
SOFT = "#a0b4ca"
CYAN = "#55e5fc"
TARGET = (255, 106, 43)
ERROR_LINE = (196, 88, 30)
TARGET_RADIUS = 17
PULSE_MS = 500
# In the 384 px drawing of the halo, its rim has a radius of 132 px.
HALO_RIM = 132 / 384
# OpenCV takes whole numbers; four extra bits keep the motion smooth between pixels.
SUBPIXEL_BITS = 4


def self_test():
    """Check the stage mapping, the visual angle and the subpixel positions."""
    np.testing.assert_allclose(stage([0, 0]), [STAGE_LEFT, STAGE_TOP])
    np.testing.assert_allclose(stage([100, 100]), [STAGE_LEFT + STAGE_WIDTH, STAGE_TOP + STAGE_HEIGHT])
    np.testing.assert_allclose(degrees(kkscore.VIEW_MM), 45)
    assert fixed([1.5, 2]) == (24, 32)


def stage(point):
    """Map page percentages to canvas pixels, keeping fractions so that the motion stays smooth."""
    return np.array([STAGE_LEFT + STAGE_WIDTH * point[0] / 100, STAGE_TOP + STAGE_HEIGHT * point[1] / 100])


def degrees(millimetres):
    """Convert a distance on the screen to a visual angle at the nominal 60 cm."""
    return float(np.degrees(np.arctan(millimetres / kkscore.VIEW_MM)))


@lru_cache(maxsize=32)
def font(size, weight):
    """Load the macOS system font in one of its named weights."""
    from PIL import ImageFont

    face = ImageFont.truetype(FONT, size)
    face.set_variation_by_name(weight)
    return face


def text(draw, position, value, size, color=WHITE, weight="Regular", anchor="lm"):
    """Write one line, aligned by its vertical center."""
    draw.text(position, value, font=font(size, weight), fill=color, anchor=anchor)


def fixed(point):
    """Turn canvas pixels into OpenCV's whole numbers with extra bits."""
    return tuple(np.rint(np.asarray(point) * 2**SUBPIXEL_BITS).astype(int).tolist())


def disc(picture, center, radius, color, width=-1):
    """Draw a smooth circle; width -1 fills it."""
    import cv2

    length = round(radius * 2**SUBPIXEL_BITS)
    cv2.circle(picture, fixed(center), length, color, width, cv2.LINE_AA, SUBPIXEL_BITS)


def draw_target(picture, center):
    """Draw the place to look at: an orange circle with a white and a thin orange edge."""
    disc(picture, center, TARGET_RADIUS + 7, TARGET)
    disc(picture, center, TARGET_RADIUS + 4, (255, 255, 255))
    disc(picture, center, TARGET_RADIUS, TARGET)


def background(median_deg):
    """Draw everything that does not move: header, light stage with the 3 x 3 grid, and the legend."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", CANVAS, BACKGROUND)
    draw = ImageDraw.Draw(image)
    text(draw, (STAGE_LEFT, 54), "DECODE", 28, CYAN, "Bold")
    text(draw, (STAGE_LEFT + 150, 54), "Webcam gaze test", 38, WHITE, "Bold")
    text(draw, (STAGE_LEFT, 112), "gaze-nc · 9-point calibration", 27, CYAN, "Bold")
    text(
        draw,
        (STAGE_RIGHT, 112),
        "MacBook Pro camera, 1080p, 30 fps   /   60 cm   /   one person",
        21,
        SOFT,
        anchor="rm",
    )

    draw.rectangle((STAGE_LEFT, STAGE_TOP, STAGE_RIGHT, STAGE_BOTTOM), STAGE_COLOR)
    for step in (1, 2):
        x, y = np.rint(stage([step * 100 / 3] * 2)).tolist()
        draw.line((x, STAGE_TOP, x, STAGE_BOTTOM), GRID_COLOR, 4)
        draw.line((STAGE_LEFT, y, STAGE_RIGHT, y), GRID_COLOR, 4)
    for index in range(9):
        x, y = stage([index % 3 * 100 / 3, index // 3 * 100 / 3])
        text(draw, (x + 20, y + 32), chr(65 + index), 30, LETTER_COLOR, "Bold")

    text(draw, (STAGE_LEFT, 972), "Distance to target", 25, SOFT)
    text(draw, (STAGE_RIGHT - 80, 972), "Median error", 25, SOFT, anchor="rm")
    text(draw, (STAGE_RIGHT, 972), f"{median_deg:.1f}°", 34, CYAN, "Bold", "rm")
    text(draw, (STAGE_LEFT + 62, 1034), "Where to look", 23)
    text(draw, (STAGE_LEFT + 322, 1034), "Webcam gaze (circle size = median error)", 23)

    small = replay.halo(58)
    image.paste(small, (STAGE_LEFT + 252, 1005), small)
    picture = np.array(image)
    draw_target(picture, (STAGE_LEFT + 24, 1034))
    return Image.fromarray(picture)


def load(trace):
    """Read the test targets and the gaze-nc points made with the second calibration."""
    data, _, events = yaw.load(trace)
    _, second, *_ = paired.validate(events)
    tests = events[18:]
    size = replay.viewport(trace)
    _, points, _ = replay.comparison_arms(trace, "gaze-nc", data, second)
    return data[:, 0], points, tests, size


def draw_moment(base, target, point, radius, age_ms):
    """Draw the target, the gaze circle and the error line on a copy of the background."""
    import cv2
    from PIL import Image

    picture = np.array(base)
    spot = stage(target)
    if age_ms < PULSE_MS:
        # One wave leads the viewer's eye to a new target.
        disc(picture, spot, TARGET_RADIUS + 10 + 45 * age_ms / PULSE_MS, TARGET, 4)
    if point is not None:
        place = stage(point)
        size = round(radius / HALO_RIM)
        halo = replay.halo(size)
        image = Image.fromarray(picture)
        corner = np.rint(place - size / 2).astype(int).tolist()
        image.paste(halo, corner, halo)
        picture = np.array(image)
        cv2.line(picture, fixed(spot), fixed(place), ERROR_LINE, 4, cv2.LINE_AA, SUBPIXEL_BITS)
        disc(picture, place, 6, (0, 125, 172))
    draw_target(picture, spot)
    # The halo may reach over the edge of the stage; the captions around it stay clean.
    clean = np.array(base)
    area = np.s_[STAGE_TOP - 6 : STAGE_BOTTOM + 7, STAGE_LEFT - 60 : STAGE_RIGHT + 61]
    clean[area] = picture[area]
    return Image.fromarray(clean)


def draw_captions(image, event, stamp, value):
    """Write the values that change: the distance, the phase and the time of the recording."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image)
    text(draw, (STAGE_LEFT + 232, 972), value, 34, CYAN, "Bold")
    moving = stamp < event["use_from_ms"]
    phase = "Eyes still move, first 0.5 s not counted" if moving else "Measuring"
    text(draw, ((STAGE_LEFT + STAGE_RIGHT) / 2 + 40, 972), phase, 23, "#ffb76b" if moving else SOFT, anchor="mm")
    text(draw, (STAGE_RIGHT, 54), f"{stamp / 1000:.1f} s", 25, SOFT, anchor="rm")


def frames(trace):
    """Yield the video frames on the clock of the recording."""
    times, points, tests, size = load(trace)
    median_mm, _, _ = kkscore.position_error(times, points, tests, size)
    radius = median_mm / kkgaze.MM_PER_CSS_PX * STAGE_WIDTH / size[0]
    print(f"median error {median_mm:.2f} mm, {degrees(median_mm):.2f} deg, circle radius {radius:.1f} px")

    base = background(degrees(median_mm))
    ends = [event["offset_ms"] for event in tests]
    start = tests[0]["onset_ms"]
    for number in range(round((ends[-1] - start) * FPS / 1000)):
        stamp = start + number * 1000 / FPS
        event = tests[np.searchsorted(ends, stamp, side="right")]
        target = np.array([event["fx"], event["fy"]]) * 100
        sample = replay.nearest(times, stamp)
        point = points[sample] if sample is not None else None
        value = "no face"
        if point is not None and np.isfinite(point).all():
            offset = np.linalg.norm(kkscore.to_mm(point, size) - kkscore.to_mm(target, size))
            value = f"{degrees(offset):.1f}°"
        else:
            point = None
        age_ms = max(stamp - event["onset_ms"], 0)
        image = draw_moment(base, target, point, radius, age_ms)
        draw_captions(image, event, stamp, value)
        yield image


def render(trace, output):
    """Write the frames to an H.264 file. An existing file is never replaced."""
    command = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pixel_format", "rgb24"]
    command += ["-video_size", f"{CANVAS[0]}x{CANVAS[1]}", "-framerate", str(FPS), "-i", "-"]
    command += ["-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p"]
    command += ["-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for image in frames(trace):
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


def main():
    """Render a paired recording, or run the numerical checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("trace", nargs="?", type=Path, help="Mesh CSV of a paired recording")
    parser.add_argument("output", nargs="?", type=Path, help="New MP4 file")
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace or not args.output:
        parser.error("Provide a mesh CSV and a new MP4 output path")
    render(args.trace, args.output)


if __name__ == "__main__":
    main()
