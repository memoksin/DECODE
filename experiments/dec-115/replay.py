"""Render target presentations and calibrated L2CS screen estimates without camera imagery."""

import argparse
import subprocess
from functools import lru_cache
from pathlib import Path

import anchors
import binocular
import compare
import depth
import drift
import jitter
import kkscore
import maps as gaze_maps
import numpy as np
import offline
import paired
import stabilize
import transfer
import yaw

FPS = 30
LEFT, TOP, WIDTH, HEIGHT = 78, 109, 1104, 693
WHITE = "#f3f8ff"
MUTED = "#a0b4ca"
CYAN = "#55e5fc"
GOLD = "#ffb76b"


def self_test():
    """Check time alignment, lost tracking, screen bounds and two-dimensional error."""
    times = np.arange(10) * 33.3
    assert nearest(times, 51) == 2
    assert nearest(times, 1200) is None
    assert pixel([0, 0]) == (LEFT, TOP)
    assert pixel([100, 100]) == (LEFT + WIDTH, TOP + HEIGHT)
    assert pixel([-10, 110])[0] < LEFT
    points = np.column_stack((times, times))
    points[2] = np.nan
    assert smooth(times, points, 2) is None
    np.testing.assert_allclose(smooth(times, points, 3), points[4])
    times[5:] += 100
    np.testing.assert_allclose(smooth(times, points, 3), (points[3] + points[4]) / 2)
    assert distance([50, 50], [53, 54], (100, 100)) == 5


def nearest(times, stamp):
    """Use the nearest decoded timestamp without holding the last sample across gaps."""
    index = min(int(np.searchsorted(times, stamp)), len(times) - 1)
    if index and abs(times[index - 1] - stamp) < abs(times[index] - stamp):
        index -= 1
    return index if abs(times[index] - stamp) <= 40 else None


def smooth(times, points, index):
    """Reduce visual jitter with a centered five-frame median inside continuous tracking."""
    if index is None or not np.isfinite(points[index]).all():
        return None
    start = end = index
    while start > max(index - 2, 0) and times[start] - times[start - 1] <= 80 and np.isfinite(points[start - 1]).all():
        start -= 1
    while (
        end < min(index + 2, len(times) - 1)
        and times[end + 1] - times[end] <= 80
        and np.isfinite(points[end + 1]).all()
    ):
        end += 1
    return np.median(points[start : end + 1], axis=0)


def distance(target, point, size):
    """Return Euclidean distance in the original browser viewport's CSS pixels."""
    return round(np.linalg.norm(np.subtract(point, target) * size / 100))


def pixel(point):
    """Map percentages to the replay canvas, preserving out-of-bounds coordinates."""
    return round(LEFT + WIDTH * point[0] / 100), round(TOP + HEIGHT * point[1] / 100)


@lru_cache(maxsize=32)
def font(size, bold):
    """Load a macOS font with Turkish glyphs."""
    from PIL import ImageFont

    name = "Arial Bold.ttf" if bold else "Arial.ttf"
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/" + name, size)


def label(draw, x, y, value, size=20, color=WHITE, bold=False, anchor="lm"):
    """Align labels by their vertical center."""
    draw.text((x, y), value, font=font(size, bold), fill=color, anchor=anchor)


@lru_cache(maxsize=4)
def halo(size=96):
    """Build a transparent cyan sight with a luminous rim, ticks and a precise center."""
    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (384, 384))
    draw = ImageDraw.Draw(image)
    for radius in range(188, 0, -1):
        alpha = int(96 * np.exp(-(((radius - 130) / 22) ** 2)) + (52 if radius < 130 else 0))
        draw.circle((192, 192), radius, (0, 192, 240, alpha))
    draw.circle((192, 192), 132, outline="#007fae", width=9)
    draw.circle((192, 192), 123, outline="#64faff", width=5)
    for angle in range(0, 360, 90):
        draw.arc((40, 40, 344, 344), angle - 12, angle + 12, "#0082ad", 8)
    draw.circle((192, 192), 17, "#007dac", "white", 5)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def canvas(title, subtitle, size):
    """Draw the original test surface, reference grid and fixed legend once per section."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1600, 900), "#091728")
    draw = ImageDraw.Draw(image)
    label(draw, LEFT, 53, "DECODE", 24, CYAN, True)
    label(draw, 225, 53, title, 30, WHITE, True)
    label(draw, 1530, 53, subtitle, 22, MUTED, anchor="rm")
    draw.rectangle((LEFT, TOP, LEFT + WIDTH, TOP + HEIGHT), "#f6f9fc")
    for step in (1, 2):
        x, y = pixel([step * 100 / 3] * 2)
        draw.line((LEFT, y, LEFT + WIDTH, y), "#c2cfdb", 2)
        draw.line((x, TOP, x, TOP + HEIGHT), "#c2cfdb", 2)
    for index in range(9):
        x, y = pixel([index % 3 * 100 / 3, index // 3 * 100 / 3])
        label(draw, x + 17, y + 23, chr(65 + index), 17, "#8498aa", True)
    label(draw, 1240, 133, "GÖSTERGELER", 17, MUTED, True)
    draw.circle((1256, 185), 10, "#080c13", "white", 2)
    draw.circle((1256, 185), 3, "#ff4848")
    label(draw, 1293, 185, "Test hedefi", 22, WHITE, True)
    draw.circle((1256, 244), 16, "#15506c", CYAN, 2)
    draw.circle((1256, 244), 3, CYAN)
    label(draw, 1293, 239, "L2CS tahmini", 22, CYAN, True)
    label(draw, 1293, 269, "5 kare medyanı", 18, MUTED)
    draw.circle((1256, 319), 5, "#a586ff")
    label(draw, 1293, 319, "Tek kare tahmini", 19)
    draw.line((1240, 366, 1530, 366), "#2c425a", 2)
    label(draw, 1240, 412, "HEDEFE UZAKLIK", 17, MUTED, True)
    label(draw, 1240, 548, f"{size[0]} × {size[1]} CSS piksel", 18, MUTED)
    draw.line((1240, 589, 1530, 589), "#2c425a", 2)
    label(draw, 1240, 635, "HEDEF   /   TAHMİN", 17, MUTED, True)
    label(draw, LEFT, 857, "3 × 3 test alanı", 19, WHITE, True)
    label(draw, 266, 857, "Çemberin merkezi bakış tahmini. Çapı sabit.", 19, MUTED)
    return image


def overlay(image, target, point, raw, size):
    """Show the error vector, flagging extrapolation without forcing a border hit."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image, "RGBA")
    x, y = pixel(target)
    expected = anchors.strict_cell(*target)
    if point is None:
        label(draw, 1240, 480, "İz yok", 35, GOLD, True)
    else:
        px, py = pixel(point)
        cell = anchors.strict_cell(*point)
        color = CYAN if cell == expected else GOLD
        outside = cell is None or anchors.strict_cell(*raw) is None
        if outside:
            # Keep extrapolated samples out of the caption and metrics.
            surface = image.copy()
        draw.line((x, y, px, py), (204, 102, 45, 170), 2)
        image.paste(halo(), (px - 48, py - 48), halo())
        if cell is None:
            # Put the direction cue at the edge, never change the measured point.
            delta = point - target
            limits = np.where(delta > 0, 100 - target, -target)
            ratios = np.divide(limits, delta, out=np.full(2, np.inf), where=delta != 0)
            edge_x, edge_y = pixel(target + delta * min(ratios))
            draw.circle((edge_x, edge_y), 7, GOLD, "#ae5520", 2)
        draw.circle(pixel(raw), 5, "#844edf", "white", 1)
        if outside:
            bounds = (LEFT - 12, TOP - 12, LEFT + WIDTH + 12, TOP + HEIGHT + 12)
            surface.paste(image.crop(bounds), bounds)
            image.paste(surface)
        label(draw, 1240, 483, f"{distance(target, point, size)} px", 54, color, True)
        name = "Dışarıda" if cell is None else chr(65 + cell)
        label(draw, 1240, 695, f"{chr(65 + expected)}   /   {name}", 34, WHITE, True)
        status = "Aynı hücre" if cell == expected else "Farklı hücre"
        label(draw, 1240, 758, "Ekran dışında" if cell is None else status, 24, color, True)
    draw.circle((x, y), 9, "#03070d", "white", 2)
    draw.circle((x, y), 2, "#f22b33")


def metadata(trace):
    """Read the paired JSON without decoding the webcam recording."""
    video = trace.resolve().parents[2] / "dec-39" / "rec" / (trace.stem.rsplit("-", 2)[0] + ".webm")
    return compare.dec39.load_meta(video)


def viewport(trace):
    """Reject an aspect ratio incompatible with the fixed canvas."""
    screen = metadata(trace)["screen"]
    size = screen["view_w"], screen["view_h"]
    if abs(size[0] / size[1] - WIDTH / HEIGHT) > 0.003:
        raise ValueError("This canvas requires the original laptop viewport ratio")
    return size


def sections(trace):
    """Use only scored test blocks, retaining complete reaction windows and actual timing."""
    data, initial, events = yaw.load(trace)
    meta = metadata(trace)
    size = viewport(trace)
    points = offline.coordinates(data, initial)
    if meta["mode"] == "depth":
        blocks, _ = depth.validate(events)
        for cm, tests in blocks.items():
            yield data[:, 0], points, tests, f"Mesafe testi   /   {cm} cm", "İlk kalibrasyon", size
    elif meta["mode"] == "drift":
        for number, (calibration, tests, triples) in enumerate(drift.validate(events), 1):
            points = offline.coordinates(data, drift.neutral(calibration))
            title = f"Sabit mesafe   /   Tur {number}   /   60 cm"
            caption = f"{number}. kalibrasyon"
            yield data[:, 0], points, tests, title, caption, size
            probes = []
            for group in triples:
                probes.extend(group)
            yield data[:, 0], points, probes, f"Geri dönüşler   /   Tur {number}", caption, size
    else:
        raise ValueError("Provide a depth or drift recording")


def frames(times, points, events, title, caption, size):
    """Match the displayed dot and gaze to the source recording clock at 30 Hz."""
    from PIL import ImageDraw

    start, stop = events[0]["onset_ms"], events[-1]["offset_ms"]
    base = canvas(title, caption, size)
    index = 0
    for frame in range(round((stop - start) * FPS / 1000)):
        stamp = start + frame * 1000 / FPS
        while stamp >= events[index]["offset_ms"]:
            index += 1
        event = events[index]
        sample = nearest(times, stamp)
        image = base.copy()
        point = smooth(times, points, sample)
        if stamp >= event["onset_ms"]:
            target = np.array([event["fx"], event["fy"]]) * 100
            overlay(image, target, point, points[sample] if sample is not None else None, size)
        draw = ImageDraw.Draw(image)
        delay = stamp < event["use_from_ms"]
        label(draw, 851, 857, "İlk 0,5 sn" if delay else "Ölçüm", 19, GOLD if delay else CYAN, True)
        label(draw, 1182, 857, f"Hedef {index + 1:02d} / {len(events)}", 19, WHITE, anchor="rm")
        label(draw, 1530, 857, f"Kayıt   {stamp / 1000:05.1f} sn", 19, MUTED, anchor="rm")
        draw.line((LEFT, 818, LEFT + WIDTH, 818), "#293e52", 4)
        draw.line((LEFT, 818, LEFT + WIDTH * (stamp - start) / (stop - start), 818), CYAN, 4)
        yield image


def comparison(trace):
    """Show the same second-round samples with the initial and repeated calibration."""
    from PIL import ImageDraw

    data, initial, events = yaw.load(trace)
    _, second = drift.validate(events)
    if not second[2]:
        raise ValueError("Comparison requires a drift trace")
    early = offline.coordinates(data, initial)
    recent = offline.coordinates(data, drift.neutral(second[0]))
    size = viewport(trace)
    tests = second[1].copy()
    for group in second[2]:
        tests.extend(group)
    times = data[:, 0]
    start = tests[0]["onset_ms"]
    title = "Aynı kayıt, iki kalibrasyon"
    base = canvas(title, "2. tur   /   60 cm", size)
    draw = ImageDraw.Draw(base)
    draw.rectangle((1220, TOP, 1599, 899), "#091728")
    draw.rectangle((LEFT, 834, 1200, 899), "#091728")
    label(draw, 1240, 145, "HEDEF", 18, MUTED, True)
    label(draw, 1240, 306, "İLK KALİBRASYON", 19, GOLD, True)
    label(draw, 1240, 545, "İKİNCİ KALİBRASYON", 19, CYAN, True)
    label(draw, LEFT, 857, "İki çember de aynı L2CS açılarının 5 karelik ekran medyanını gösterir.", 20, MUTED)
    ends = [event["offset_ms"] for event in tests]
    for frame in range(round((ends[-1] - start) * FPS / 1000)):
        stamp = start + frame * 1000 / FPS
        event = tests[np.searchsorted(ends, stamp, side="right")]
        index = nearest(times, stamp)
        target = np.array([event["fx"], event["fy"]]) * 100
        image = base.copy()
        draw = ImageDraw.Draw(image, "RGBA")
        x, y = pixel(target)
        cell = anchors.strict_cell(*target)
        label(draw, 1240, 217, f"Hücre {chr(65 + cell)}", 36, WHITE, True)
        for points, row, color in ((early, 370, GOLD), (recent, 610, CYAN)):
            compare_marker(image, smooth(times, points, index), target, size, row, color)
        draw.circle((x, y), 9, "#03070d", "white", 2)
        draw.circle((x, y), 2, "#f22b33")
        label(draw, 1240, 758, "İlk 0,5 sn" if stamp < event["use_from_ms"] else "Ölçüm", 21, MUTED)
        label(draw, 1530, 857, f"Kayıt   {stamp / 1000:05.1f} sn", 19, MUTED, anchor="rm")
        draw.line((LEFT, 818, LEFT + WIDTH * (stamp - start) / (ends[-1] - start), 818), CYAN, 4)
        yield image


def compare_marker(image, point, target, size, row, color):
    """Draw the distance and cell for one arm, with no border reassignment."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image, "RGBA")
    if point is None:
        label(draw, 1240, row, "İz yok", 28)
        return
    cell = anchors.strict_cell(*point)
    label(draw, 1240, row, f"{distance(target, point, size)} px", 44, color, True)
    if cell is None:
        label(draw, 1240, row + 60, "Ekran dışında", 24)
        return
    location = pixel(point)
    if color == GOLD:
        draw.circle(location, 29, (255, 142, 0, 56), "#da7400", 3)
        draw.circle(location, 4, "#da7400")
    else:
        x, y = location
        image.paste(halo(), (x - 48, y - 48), halo())
    match = "Aynı hücre" if cell == anchors.strict_cell(*target) else "Farklı hücre"
    label(draw, 1240, row + 60, f"{chr(65 + cell)}   /   {match}", 23)


def panel(image, left, target, point, size, color):
    """Show one synchronized estimate on a reduced viewport and report its distance."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image, "RGBA")
    scale = np.array([7.2, 4.52])
    origin = np.array([left, 205])
    x, y = np.rint(origin + target * scale).astype(int).tolist()
    if point is None or not np.isfinite(point).all():
        status = "İz yok"
    else:
        status = f"{distance(target, point, size)} px"
        if anchors.strict_cell(*point) is None:
            status += "   /   Ekran dışında"
        else:
            px, py = np.rint(origin + point * scale).astype(int).tolist()
            draw.line((x, y, px, py), (185, 90, 30, 180), 2)
            if color == GOLD:
                draw.circle((px, py), 22, (255, 164, 40, 65), "#cd6200", 2)
                draw.circle((px, py), 3, "#cd6200")
            else:
                marker = halo().resize((64, 64))
                image.paste(marker, (px - 32, py - 32), marker)
    draw.circle((x, y), 8, "#080c13", "white", 2)
    draw.circle((x, y), 2, "#f22b33")
    label(draw, left, 717, "Hedefe uzaklık", 21, MUTED)
    label(draw, left + 180, 717, status, 26, color, True)


def comparison_arms(trace, mode, data, second):
    """Match the display medians to the selected experiment's calibration maps."""
    if mode == "gaze-nc":
        times = data[:, 0]
        labels = np.array(drift.positions(second)) * 100
        angles = data[:, 1:3]
        raw = gaze_maps.affine(transfer.medians(times, angles, second), labels, angles)
        table = kkscore.load_predictions(trace, mode, times)
        candidate = table[:, 5:7]
        if table.shape[1] != 9:
            raise ValueError("Expected predictions from two calibrations")
        return (
            jitter.stabilize(times, raw, raw)[0],
            jitter.stabilize(times, candidate, candidate)[0],
            "gaze-nc · 9 nokta",
        )
    if mode == "ensemble":
        maps, _ = binocular.pilot_maps(trace, data, second)
        combined = binocular.combine(*maps)
        baseline = jitter.stabilize(data[:, 0], maps[0], maps[0])[0]
        alternative = jitter.stabilize(data[:, 0], combined, combined)[0]
        return baseline, alternative, "L2CS ve Intel göz modeli · eşit ortalama"
    _, baseline, _, alternative = jitter.arms(data, second)
    if mode == "crop":
        stable = trace.with_name(trace.stem.rsplit("-", 2)[0] + "-stable.csv")
        alternative = jitter.arms(stabilize.substitute(data, stable), second)[1]
        return baseline, alternative, "Yüz kutusu yumuşatıldı"
    return baseline, alternative, "Kısa filtre"


def jitter_frames(trace, mode):
    """Compare the original display with a single intervention in the paired test."""
    from PIL import Image, ImageDraw

    data, _, events = yaw.load(trace)
    if mode == "gaze-nc" and len(events) == 108:
        _, (second, _, _) = drift.validate(events)
        tests = events[63:]
    else:
        _, second, _, _, _ = paired.validate(events)
        tests = events[18:]
    size = viewport(trace)
    baseline, alternative, heading = comparison_arms(trace, mode, data, second)
    times = data[:, 0]
    base = Image.new("RGB", (1600, 900), "#091728")
    draw = ImageDraw.Draw(base)
    label(draw, 52, 65, "DECODE", 24, CYAN, True)
    title = "Yüz ve göz modelleri" if mode in ("ensemble", "gaze-nc") else "Bakış tahmininde titreme"
    label(draw, 216, 65, title, 34, WHITE, True)
    for left, color, title in ((52, GOLD, "L2CS · yüz modeli"), (828, CYAN, heading)):
        label(draw, left, 151, title, 26, color, True)
        draw.rectangle((left, 205, left + 720, 657), "#f6f9fc")
        for step in (1, 2):
            x, y = left + 240 * step, 205 + round(452 * step / 3)
            draw.line((x, 205, x, 657), "#bacbdc", 2)
            draw.line((left, y, left + 720, y), "#bacbdc", 2)
    label(draw, 52, 835, "Siyah nokta hedefi, çemberin merkezi tahmini gösterir.", 22, WHITE)
    label(draw, 1548, 835, "Aynı kare   /   Aynı hedefler   /   30 fps", 21, MUTED, anchor="rm")
    start = tests[0]["onset_ms"]
    ends = [event["offset_ms"] for event in tests]
    for frame in range(round((ends[-1] - start) * FPS / 1000)):
        stamp = start + frame * 1000 / FPS
        event = tests[np.searchsorted(ends, stamp, side="right")]
        index = nearest(times, stamp)
        target = np.array([event["fx"], event["fy"]]) * 100
        image = base.copy()
        draw = ImageDraw.Draw(image)
        name = "Geri dönüş" if event["set"] == "return" else "Uzun hedef"
        if mode == "gaze-nc":
            phase = "İlk 0,5 sn" if stamp < event["use_from_ms"] else "Ölçüm"
            label(draw, 800, 766, phase + "   /   Tek kişi · 5 kare medyanı", 21, MUTED, anchor="mm")
        label(draw, 1548, 65, f"{name}   /   {stamp / 1000:.1f} sn", 23, MUTED, anchor="rm")
        for left, color, points in ((52, GOLD, baseline), (828, CYAN, alternative)):
            panel(image, left, target, points[index] if index is not None else None, size, color)
        yield image


def playback(trace, mode):
    """Choose one continuous comparison or the ordinary sequence of test sections."""
    if mode in ("jitter", "crop", "ensemble", "gaze-nc"):
        yield from jitter_frames(trace, mode)
    elif mode == "compare":
        yield from comparison(trace)
    else:
        for section in sections(trace):
            yield from frames(*section)


def render(trace, output, mode):
    """Stream RGB frames to an H.264 file without reading or embedding webcam pixels."""
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1600x900",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for image in playback(trace, mode):
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


def main():
    """Render a local pilot or run numerical tests without optional graphics packages."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--gaze-nc", dest="mode", action="store_const", const="gaze-nc", help="Compare L2CS with gaze-nc"
    )
    modes.add_argument("--jitter", dest="mode", action="store_const", const="jitter", help="Compare display filters")
    modes.add_argument("--ensemble", dest="mode", action="store_const", const="ensemble", help="Compare gaze models")
    modes.add_argument("--crop", dest="mode", action="store_const", const="crop", help="Compare face boxes")
    modes.add_argument(
        "--compare",
        dest="mode",
        action="store_const",
        const="compare",
        help="Overlay both maps on the second drift round",
    )
    parser.add_argument("trace", nargs="?", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    if args.test:
        return self_test()
    if not args.trace or not args.output:
        parser.error("Provide a mesh CSV and a new MP4 output path")
    render(args.trace, args.output, args.mode)


if __name__ == "__main__":
    main()
