"""DEC-85: turn session data into the results in the Interviewer's report.

    python results.py           read synthetic_sessions.json, write results.json and the preview page
    python results.py --test    self-check (stdlib only)

For each Developer, DEC-68 string matching gives the predicted class and the similarity to both trending
paths. A calibration error above the limit marks the result as unreliable; the result is still kept, because
the Interviewer sees it together with the warning (SDD Sequence 2). report.html only displays these values.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src/sta"))

from compare import classify

# Same value as LIMIT_DEG in experiments/dec-69/calibration.html. Placeholder: the team has not decided it yet.
CALIBRATION_LIMIT_DEG = 2.0


def developer_result(developer: dict, trending_paths: dict) -> dict:
    """Predicted class, similarities in percent, and reliability of one Developer."""
    label, novice, experienced = classify(
        developer["sequence"], trending_paths["novice"], trending_paths["experienced"]
    )
    error = developer["calibration_error_deg"]
    return {
        "name": developer["name"],
        "predicted_class": label,
        "similarity_pct": {"experienced": round(experienced, 1), "novice": round(novice, 1)},
        "calibration_error_deg": error,
        "reliable": error <= CALIBRATION_LIMIT_DEG,
    }


def build_results(data: dict) -> dict:
    """Results of every session, as a dict ready for JSON."""
    sessions = []
    for session in data["sessions"]:
        developers = [developer_result(developer, data["trending_paths"]) for developer in session["developers"]]
        sessions.append({**session, "developers": developers})
    return {
        "synthetic": data["synthetic"],
        "calibration_limit_deg": CALIBRATION_LIMIT_DEG,
        "sessions": sessions,
    }


def self_test():
    """Check the class, the similarities and the reliability limit on small hand-made input."""
    paths = {"novice": "ABCD", "experienced": "AEHI"}
    at_limit = {"name": "D1", "sequence": "AEHI", "calibration_error_deg": CALIBRATION_LIMIT_DEG}
    above_limit = {"name": "D2", "sequence": "ABCD", "calibration_error_deg": CALIBRATION_LIMIT_DEG + 0.1}
    data = {
        "synthetic": True,
        "trending_paths": paths,
        "sessions": [{"name": "S", "developers": [at_limit, above_limit]}],
    }
    first, second = build_results(data)["sessions"][0]["developers"]
    assert first["predicted_class"] == "experienced" and first["reliable"]
    assert first["similarity_pct"] == {"experienced": 100.0, "novice": 25.0}
    # an unreliable result keeps its class and similarities
    assert second["predicted_class"] == "novice" and not second["reliable"]
    print("ok")


def main():
    """Parse arguments, then write results.json or run the self-check."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run the self-check")
    if parser.parse_args().test:
        self_test()
        return
    data = json.loads((HERE / "synthetic_sessions.json").read_text(encoding="utf-8"))
    out = HERE / "results.json"
    out.write_text(json.dumps(build_results(data), indent=2) + "\n", encoding="utf-8")
    template = HERE.parents[1] / "src/analysis/report.html"
    (HERE / "report.html").write_bytes(template.read_bytes())
    print(f"wrote {out} and report.html")


if __name__ == "__main__":
    main()
