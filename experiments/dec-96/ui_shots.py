"""DEC-96: take the UI-1, UI-2 and UI-3 images of the final report from the DEC-116 screens.

    uv run --no-project --python 3.12 --with playwright python experiments/dec-96/ui_shots.py

Uses the installed Google Chrome and a fake camera (?fake=1), so no person is recorded.
Writes ui-1-consent.png, ui-2-calibration.png and ui-3-live-session.png to docs/final/ui/.
"""

import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SCREENS = ROOT / "experiments" / "dec-116"
OUT = ROOT / "docs" / "final" / "ui"


def start_server() -> http.server.ThreadingHTTPServer:
    """Serve the DEC-116 screens on a free local port, in the background."""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SCREENS))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def take_shots(address: str) -> None:
    """Open the session page, save consent and the fifth calibration dot, then the Interviewer's live page."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
        page.goto(f"{address}/session.html?fake=1", wait_until="networkidle")
        page.check("#agree")
        page.screenshot(path=OUT / "ui-1-consent.png")
        page.click("#accept")
        page.click("#calibration-begin")
        page.get_by_text("Point 5 of 9").wait_for()
        page.wait_for_timeout(900)  # the dot needs 450 ms to reach its place
        page.screenshot(path=OUT / "ui-2-calibration.png")
        page.goto(f"{address}/interviewer-live.html", wait_until="networkidle")
        page.screenshot(path=OUT / "ui-3-live-session.png")
        browser.close()


def main() -> None:
    """Start the server, take the images, stop the server."""
    server = start_server()
    take_shots(f"http://127.0.0.1:{server.server_port}")
    server.shutdown()


if __name__ == "__main__":
    main()
