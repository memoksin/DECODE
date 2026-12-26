"""Render one gaze-nc test as a demo video: a target to look at and a Liquid Glass circle at the estimated gaze.

The radius of the circle is the median error of the same recording. No camera image is read or shown.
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
STAGE_LEFT, STAGE_TOP, STAGE_WIDTH, STAGE_HEIGHT = 48, 128, 1440, 903
CARD = (1528, 128, 1872, 1031)
WALL = Path(__file__).resolve().parent.parent / "dec-116" / "wall.svg"
FONT = "/System/Library/Fonts/SFNS.ttf"
WHITE = "#ffffff"
SOFT = "#cfe0f2"
ACCENT = "#79eee7"
TARGET = "#ff7a3d"
TARGET_SIZE = 64
LABEL_MS = 1500
MARGIN = 60
# The flat middle of the glass circle ends here, as a share of its radius.
FLAT = 0.5


def self_test():
    """Check the stage mapping, the visual angle and that the middle of the glass does not bend the picture."""
    np.testing.assert_allclose(stage([0, 0]), [STAGE_LEFT, STAGE_TOP])
    np.testing.assert_allclose(stage([100, 100]), [STAGE_LEFT + STAGE_WIDTH, STAGE_TOP + STAGE_HEIGHT])
    np.testing.assert_allclose(degrees(kkscore.VIEW_MM), 45)
    radii = np.array([0, 0.5, 0.99])
    shift = bend(radii)
    assert shift[0] == shift[1] == 0
    assert 0 < shift[2] < 1


def stage(point):
    """Map page percentages to canvas pixels, keeping fractions so that the motion stays smooth."""
    return np.array([STAGE_LEFT + STAGE_WIDTH * point[0] / 100, STAGE_TOP + STAGE_HEIGHT * point[1] / 100])


def degrees(millimetres):
    """Convert a distance on the screen to a visual angle at the nominal 60 cm."""
    return float(np.degrees(np.arctan(millimetres / kkscore.VIEW_MM)))


def bend(relative_radius):
    """Return how strongly the glass pulls the picture inwards: zero in the middle, strong at the rim."""
    slope = np.clip((relative_radius - FLAT) / (1 - FLAT), 0, 1)
    # The edge has the profile of a quarter circle, so the bend rises steeply at the very rim.
    return 0.62 * (1 - np.sqrt(1 - slope**2))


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


def target_sprite(size=TARGET_SIZE):
    """Draw a bullseye with a white edge, at four times the size for smooth circles."""
    from PIL import Image, ImageDraw

    big = size * 4
    image = Image.new("RGBA", (big, big))
    draw = ImageDraw.Draw(image)
    rings = ((0.47, WHITE), (0.41, TARGET), (0.29, WHITE), (0.18, TARGET))
    for share, color in rings:
        draw.circle((big / 2, big / 2), big * share, color)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def background(median_deg):
    """Draw everything that does not move: wallpaper, 3 x 3 grid, title and the information card."""
    import io

    from PIL import Image, ImageDraw, ImageFilter

    width, height = CANVAS
    png = subprocess.run(["rsvg-convert", "-w", str(width), str(WALL)], check=True, capture_output=True).stdout
    wall = Image.open(io.BytesIO(png)).convert("RGB")
    top = (wall.height - height) // 2
    wall = wall.crop((0, top, width, top + height))

    shade = Image.new("L", CANVAS, 70)
    draw = ImageDraw.Draw(shade)
    stage_box = (STAGE_LEFT, STAGE_TOP, STAGE_LEFT + STAGE_WIDTH, STAGE_TOP + STAGE_HEIGHT)
    draw.rounded_rectangle(stage_box, 26, 34)
    image = Image.composite(Image.new("RGB", CANVAS, "#071328"), wall, shade)

    # The card is frosted: a blurred and darker copy of the wallpaper behind it.
    frosted = Image.blend(wall.filter(ImageFilter.GaussianBlur(26)), Image.new("RGB", CANVAS, "#0b1732"), 0.62)
    card_mask = Image.new("L", CANVAS)
    ImageDraw.Draw(card_mask).rounded_rectangle(CARD, 28, 255)
    image.paste(frosted, mask=card_mask)

    draw = ImageDraw.Draw(image, "RGBA")
    draw.rounded_rectangle(CARD, 28, outline=(255, 255, 255, 80), width=2)
    draw.rounded_rectangle(stage_box, 26, outline=(255, 255, 255, 90), width=2)
    # A fine pattern shows the viewer how the glass bends the picture.
    for x in np.arange(STAGE_LEFT + 30, STAGE_LEFT + STAGE_WIDTH, 30).tolist():
        for y in np.arange(STAGE_TOP + 30, STAGE_TOP + STAGE_HEIGHT, 30).tolist():
            draw.circle((x, y), 2, (255, 255, 255, 48))
    for step in (1, 2):
        x, y = np.rint(stage([step * 100 / 3] * 2)).tolist()
        draw.line((x, STAGE_TOP, x, STAGE_TOP + STAGE_HEIGHT), (255, 255, 255, 75), 2)
        draw.line((STAGE_LEFT, y, STAGE_LEFT + STAGE_WIDTH, y), (255, 255, 255, 75), 2)

    text(draw, (STAGE_LEFT, 68), "DECODE", 30, ACCENT, "Bold")
    text(draw, (STAGE_LEFT + 160, 68), "How well does a webcam follow the eyes?", 36, WHITE, "Semibold")
    draw_card(image, draw, median_deg)
    return image


def draw_card(image, draw, median_deg):
    """Write the legend and the fixed facts of the recording."""
    left, right = CARD[0] + 32, CARD[2] - 32
    sprite = target_sprite(56)
    image.paste(sprite, (left, 172), sprite)
    text(draw, (left + 76, 200), "Where to look", 27, WHITE, "Semibold")
    text(draw, (left + 76, 278), "Webcam gaze", 27, WHITE, "Semibold")
    text(draw, (left + 76, 310), "gaze-nc model", 21, SOFT)
    draw.line((left, 368, right, 368), (255, 255, 255, 60), 2)
    text(draw, (left, 412), "Distance now", 23, SOFT)
    draw.line((left, 560, right, 560), (255, 255, 255, 60), 2)
    text(draw, (left, 604), "Median error", 23, SOFT)
    text(draw, (left, 662), f"{median_deg:.1f}°", 58, ACCENT, "Bold")
    text(draw, (left, 716), "= radius of the circle", 21, SOFT)
    draw.line((left, 764, right, 764), (255, 255, 255, 60), 2)
    facts = ("MacBook Pro camera", "1080p, 30 fps", "60 cm, with glasses", "One person, one recording")
    for row, fact in enumerate(facts):
        text(draw, (left, 806 + 38 * row), fact, 22, SOFT)


def refract(frame, center, radius, xs, ys):
    """Look through the glass at every pixel, averaging four points per pixel for clean edges."""
    import cv2

    total = np.zeros((*xs.shape, 3))
    for shift_x, shift_y in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)):
        dx, dy = xs + shift_x - center[0], ys + shift_y - center[1]
        pull = bend(np.minimum(np.hypot(dx, dy) / radius, 1))
        # Blue bends more than red, as in real glass. This splits the colors near the rim.
        for channel, strength in enumerate((0.96, 1.0, 1.04)):
            scale = 1 - pull * strength
            map_x = (center[0] + dx * scale).astype(np.float32)
            map_y = (center[1] + dy * scale).astype(np.float32)
            total[:, :, channel] += cv2.remap(frame[:, :, channel], map_x, map_y, cv2.INTER_LINEAR)
    return total / 4


def light_glass(glass, dx, dy, radius):
    """Add what makes clear glass visible: vivid colors, a bright rim, a top reflection and inner shade."""
    distance = np.hypot(dx, dy)
    depth = np.maximum(radius - distance, 0)
    gray = glass.mean(axis=2, keepdims=True)
    glass = np.clip(gray + (glass - gray) * 1.2, 0, 255)
    glass += (255 - glass) * 0.07

    # Light comes from the top left. The rim is bright there and at the opposite side, and dim between.
    facing = -(dx + dy) / (np.sqrt(2) * np.maximum(distance, 1))
    lit = np.clip(facing, 0, 1)
    echo = np.clip(-facing, 0, 1)
    glass *= 1 - (0.30 * echo * np.exp(-(((depth - 0.16 * radius) / (0.12 * radius)) ** 2)))[:, :, None]
    sheen = 0.42 * lit**2 * np.exp(-depth / (0.20 * radius)) + 0.24 * echo**3 * np.exp(-depth / (0.10 * radius))
    line = np.exp(-(((depth - 1.5) / 1.3) ** 2)) * (0.30 + 0.70 * np.maximum(lit, 0.8 * echo) ** 1.4)
    return glass + (255 - glass) * np.clip(sheen + line, 0, 1)[:, :, None]


def glass_circle(frame, center, radius):
    """Lay a clear glass circle over the picture in place, with a soft shadow below it."""
    half = int(np.ceil(radius)) + MARGIN
    column, row = np.floor(center).astype(int)
    x0, y0 = max(column - half, 0), max(row - half, 0)
    x1, y1 = min(column + half, frame.shape[1]), min(row + half, frame.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    dx, dy = xs - center[0], ys - center[1]
    glass = light_glass(refract(frame, center, radius, xs, ys), dx, dy, radius)

    patch = frame[y0:y1, x0:x1].astype(float)
    below = np.maximum(np.hypot(dx, dy - 0.14 * radius) - 0.96 * radius, 0)
    patch *= 1 - 0.45 * np.exp(-((below / (0.26 * radius)) ** 2))[:, :, None]
    inside = np.clip(radius - np.hypot(dx, dy) + 0.5, 0, 1)[:, :, None]
    frame[y0:y1, x0:x1] = np.clip(glass * inside + patch * (1 - inside), 0, 255).astype(np.uint8)


def draw_target_note(draw, position, age_ms, above):
    """Name a new target for a moment and send out one wave to catch the viewer's eye."""
    if age_ms > LABEL_MS:
        return
    x, y = position
    if age_ms < 500:
        share = age_ms / 500
        draw.circle((x, y), 32 + 60 * share, outline=(255, 122, 61, round(230 * (1 - share))), width=5)
    label_y = y - 60 if above else y + 60
    draw.rounded_rectangle((x - 66, label_y - 20, x + 66, label_y + 20), 20, (8, 19, 41, 225))
    text(draw, (x, label_y), "Look here", 23, WHITE, "Semibold", "mm")


def load(trace):
    """Read the test targets and the gaze-nc points made with the second calibration."""
    data, _, events = yaw.load(trace)
    _, second, *_ = paired.validate(events)
    tests = events[18:]
    size = replay.viewport(trace)
    _, points, _ = replay.comparison_arms(trace, "gaze-nc", data, second)
    return data[:, 0], points, tests, size


def frames(trace):
    """Yield the video frames on the clock of the recording."""
    from PIL import Image, ImageDraw

    times, points, tests, size = load(trace)
    median_mm, _, _ = kkscore.position_error(times, points, tests, size)
    radius = median_mm / kkgaze.MM_PER_CSS_PX * STAGE_WIDTH / size[0]
    print(f"median error {median_mm:.2f} mm, {degrees(median_mm):.2f} deg, circle radius {radius:.1f} px")

    base = background(degrees(median_mm))
    legend = np.array(base)
    glass_circle(legend, np.array([CARD[0] + 60, 292]), 27)
    base = Image.fromarray(legend)
    sprite = target_sprite()
    ends = [event["offset_ms"] for event in tests]
    start = tests[0]["onset_ms"]
    for number in range(round((ends[-1] - start) * FPS / 1000)):
        stamp = start + number * 1000 / FPS
        event = tests[np.searchsorted(ends, stamp, side="right")]
        target = np.array([event["fx"], event["fy"]]) * 100
        spot = np.rint(stage(target)).astype(int).tolist()
        sample = replay.nearest(times, stamp)
        point = points[sample] if sample is not None else None
        tracked = point is not None and np.isfinite(point).all()

        image = base.copy()
        draw = ImageDraw.Draw(image, "RGBA")
        # The name goes to the side away from the gaze, but never outside the stage.
        above = spot[1] > STAGE_TOP + 90 and (not tracked or point[1] > target[1] or target[1] > 85)
        draw_target_note(draw, spot, max(stamp - event["onset_ms"], 0), above)
        image.paste(sprite, (spot[0] - TARGET_SIZE // 2, spot[1] - TARGET_SIZE // 2), sprite)
        value = "no face"
        if tracked:
            picture = np.array(image)
            glass_circle(picture, stage(point), radius)
            image = Image.fromarray(picture)
            offset = np.linalg.norm(kkscore.to_mm(point, size) - kkscore.to_mm(target, size))
            value = f"{degrees(offset):.1f}°"
        draw = ImageDraw.Draw(image, "RGBA")
        text(draw, (CARD[0] + 32, 482), value, 72, WHITE, "Bold")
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
