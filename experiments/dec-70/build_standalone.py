"""DEC-70: pack web/session.html, the consent page and the code page into one HTML file.

  build_standalone.py            writes local/dec-70/dec-70-session.zip with decode-session.html inside
  build_standalone.py --test     self-check

The file records without a server and works from a double click, so team members need no setup.
"""

import argparse
import base64
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = ROOT / "experiments"
OUTPUT = ROOT / "local" / "dec-70" / "dec-70-session.zip"
CODE_IMAGE = "code/LengthOfLast.png"

# The consent page describes the upload to the server. Here the video stays on the computer until it is sent.
CONSENT_CHANGES = {
    "Your video is recorded in your browser and uploaded after the session.": (
        "Your video is recorded in your browser and stays on this computer. You send it to Mehmet yourself."
    ),
    "The video is deleted after analysis.": "Mehmet keeps the video on his computer, only for this research.",
}


def replace_once(text, old, new):
    """Replace `old`, and stop when the source page no longer holds it exactly once."""
    if text.count(old) != 1:
        raise ValueError(f"expected exactly once, found {text.count(old)} times: {old}")
    return text.replace(old, new)


def standalone_html():
    """The session page with the other pages embedded as JSON."""
    consent = (EXPERIMENTS / "dec-90" / "consent.html").read_text(encoding="utf-8")
    for old, new in CONSENT_CHANGES.items():
        consent = replace_once(consent, old, new)
    code = (EXPERIMENTS / "dec-83" / "code-view.html").read_text(encoding="utf-8")
    image = base64.b64encode((EXPERIMENTS / "dec-83" / CODE_IMAGE).read_bytes()).decode("ascii")
    code = replace_once(code, f'"{CODE_IMAGE}"', f'"data:image/png;base64,{image}"')
    # "<\/" is the same JSON text, but cannot close the script element that holds it
    pages = json.dumps({"consent": consent, "code": code}).replace("</", "<\\/")
    session = (EXPERIMENTS / "dec-70" / "web" / "session.html").read_text(encoding="utf-8")
    embedded = f'<script type="application/json" id="embedded">{pages}</script>\n\n<script>\n  "use strict";'
    return replace_once(session, '<script>\n  "use strict";', embedded)


def self_test():
    """Check that the pages survive embedding and that no page is loaded from outside the file."""
    html = standalone_html()
    start = html.index('id="embedded">') + len('id="embedded">')
    pages = json.loads(html[start : html.index("</script>", start)])
    assert pages["code"].endswith("</html>\n") and CODE_IMAGE not in pages["code"]
    assert "uploaded after the session" not in pages["consent"]
    try:
        replace_once("aa", "a", "b")
    except ValueError:
        print("self-test ok")
        return
    raise AssertionError("a repeated text was replaced")


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        self_test()
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("decode-session.html", standalone_html())
    print(f"written {OUTPUT}")


if __name__ == "__main__":
    main()
