"""DEC-96: take the UI-1, UI-2 and UI-3 images of the final report in a real MiroTalk meeting.

    uv run --no-project --python 3.12 --with playwright --with pillow python experiments/dec-96/ui_shots.py

Needs the packages of the meeting server once: scripts/windows/setup.ps1 or scripts/macos/setup.
The meeting runs only on this computer. An Interviewer and a Developer join in two Google Chrome windows with
drawn fake cameras, so no person is recorded. The analysis is off, and the session is stopped at the end, which
deletes its video. Writes four images to docs/final/ui/.
"""

import io
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
MIROTALK = ROOT / "app" / "mirotalk"
CONFIG = MIROTALK / "app" / "src" / "config.js"
OUT = ROOT / "docs" / "final" / "ui"
PORT = 3917  # not 3010, so that a running DECODE is left alone
ADDRESS = f"http://localhost:{PORT}"
# CSS size of a 15.6-inch Full HD laptop screen at 125% scaling; the Developer's screens run in full screen.
VIEWPORT = {"width": 1536, "height": 864}
CAMERA_SIZE = (1280, 720)
CAMERA_COLOURS = {"Interviewer": "#2c4a73", "Developer": "#2d6660"}
PERSON = "#cfe3f5"


def write_camera_film(path: Path, colour: str) -> None:
    """Write a one-second film of a person symbol; Chrome plays it in a loop as the webcam.

    It has no text, because MiroTalk mirrors a person's own picture. The call shows the names itself.
    """
    image = Image.new("RGB", CAMERA_SIZE, colour)
    draw = ImageDraw.Draw(image)
    draw.pieslice((490, 400, 790, 740), 180, 360, fill=PERSON)
    draw.ellipse((565, 220, 715, 370), fill=PERSON)
    frame = io.BytesIO()
    image.save(frame, "JPEG", quality=92)
    path.write_bytes(frame.getvalue() * 30)


def start_server(log_path: Path) -> subprocess.Popen:
    """Start MiroTalk for this computer only and wait until it answers."""
    if not CONFIG.exists():
        shutil.copy(CONFIG.with_name("config.template.js"), CONFIG)
    settings = {
        "NODE_ENV": "production",
        "JWT_SECRET": secrets.token_hex(32),
        "SERVER_LISTEN_IP": "127.0.0.1",
        "SERVER_LISTEN_PORT": str(PORT),
        "SERVER_HOST_URL": ADDRESS,
        "SFU_LISTEN_IP": "127.0.0.1",
        "SFU_ANNOUNCED_IP": "127.0.0.1",
        "SFU_NUM_WORKERS": "1",
        "RECORDING_ENABLED": "true",
        "STATS_ENABLED": "false",
        "DECODE_ONLY_OPENED": "true",
        "DECODE_PUBLIC_URL": ADDRESS,
    }
    with log_path.open("w", encoding="utf-8") as log:
        server = subprocess.Popen(
            ["node", "app/src/Server.js"], cwd=MIROTALK, env={**os.environ, **settings}, stdout=log, stderr=log
        )
    for _ in range(60):
        if server.poll() is not None:
            break
        try:
            urllib.request.urlopen(f"{ADDRESS}/decode/open.html", timeout=2)
            return server
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.5)
    server.kill()
    raise RuntimeError(f"MiroTalk did not start, see {log_path}")


def join(playwright, name: str, film: Path) -> Page:
    """Open a Chrome window whose webcam plays the film."""
    browser = playwright.chromium.launch(
        channel="chrome",
        args=[
            "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream",
            f"--use-file-for-fake-video-capture={film}",
        ],
    )
    page = browser.new_page(viewport=VIEWPORT, device_scale_factor=2)
    page.set_default_timeout(20_000)
    page.on("pageerror", lambda error: print(f"{name}: {error}"))
    return page


def wait_for_cameras(page: Page) -> None:
    """Wait until both cameras are visible in the call."""
    page.wait_for_function(
        """() => [...document.querySelectorAll('video')].filter(
            (video) => video.offsetWidth > 100 && video.videoWidth > 0 && video.currentTime > 0
        ).length >= 2""",
        timeout=40_000,
    )
    page.wait_for_timeout(1500)  # the tiles move to their places


def open_meeting(interviewer: Page, developer: Page) -> None:
    """The Interviewer opens a session with the button; both join it."""
    interviewer.goto(f"{ADDRESS}/decode/open.html")
    answer = interviewer.evaluate(
        "fetch('/decode/open', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'})"
        ".then((response) => response.json())"
    )
    print("session", json.dumps(answer))
    room = answer["hostUrl"].split("?")[0]
    interviewer.goto(ADDRESS + answer["hostUrl"])
    interviewer.locator("#launcher").wait_for()
    developer.goto(f"{ADDRESS}{room}?name=Developer&notify=0")
    developer.wait_for_function("typeof rc !== 'undefined' && Boolean(rc?.socket)")


def take_images(interviewer: Page, developer: Page) -> None:
    """Go through one session up to the reading step and save the four images."""
    wait_for_cameras(interviewer)
    wait_for_cameras(developer)
    interviewer.click("#launcher")
    interviewer.locator("#developer option", has_text="Developer").wait_for(state="attached")
    interviewer.click("#start")
    developer.check("#agree")
    developer.wait_for_timeout(500)
    developer.screenshot(path=OUT / "ui-1-consent.png")
    developer.click("#accept")
    developer.click("#calibration-begin")
    developer.get_by_text("Point 5 of 9").wait_for()
    developer.wait_for_timeout(900)  # the dot needs 450 ms to reach its place
    developer.screenshot(path=OUT / "ui-2-calibration.png")
    developer.click("#calibration-continue", timeout=60_000)
    developer.locator("#code-image").wait_for()
    interviewer.locator("#end-analysis").wait_for()
    developer.wait_for_timeout(500)
    developer.screenshot(path=OUT / "ui-3-live-session.png")
    interviewer.mouse.move(400, 700)  # the call shows its names and buttons while the mouse moves
    interviewer.wait_for_timeout(500)
    interviewer.screenshot(path=OUT / "ui-3-interviewer-panel.png")


def main() -> None:
    """Run the meeting, take the images, delete the recording, stop the server."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        films = {}
        for name, colour in CAMERA_COLOURS.items():
            films[name] = Path(folder) / f"{name.lower()}.mjpeg"
            write_camera_film(films[name], colour)
        server = start_server(Path(tempfile.gettempdir()) / "decode-ui-shots.log")
        try:
            with sync_playwright() as playwright:
                interviewer = join(playwright, "Interviewer", films["Interviewer"])
                developer = join(playwright, "Developer", films["Developer"])
                try:
                    open_meeting(interviewer, developer)
                    take_images(interviewer, developer)
                except Exception:
                    interviewer.screenshot(path=Path(tempfile.gettempdir()) / "decode-interviewer.png")
                    developer.screenshot(path=Path(tempfile.gettempdir()) / "decode-developer.png")
                    raise
                finally:
                    # The server deletes the video of a session that is stopped.
                    interviewer.evaluate("rc?.socket?.emit('decodeStop')")
                    interviewer.wait_for_timeout(1000)
        finally:
            server.kill()


if __name__ == "__main__":
    main()
