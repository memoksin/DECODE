"""Self-checks for predict."""

import json
import tempfile
from pathlib import Path

from predict import merge_repeats, predict


def self_test() -> int:
    """Check merging, the decision, bad input and the paths-file round trip without STA."""
    data = {"code": "Code_A", "paths": {"novice": "ABCD", "experienced": "AEHI"}}
    assert merge_repeats("AAEEEHHIA") == "AEHIA"
    result = predict("aaehhi", data)
    assert result["prediction"] == "experienced" and result["sequence_length"] == 4
    assert result["similarity_percent"] == {"novice": 25.0, "experienced": 100.0}
    for bad_sequence in ("", "ABZ"):
        try:
            predict(bad_sequence, data)
        except ValueError:
            continue
        raise AssertionError(f"{bad_sequence!r} should be refused")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "paths.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        assert predict("ABCD", json.loads(path.read_text(encoding="utf-8")))["prediction"] == "novice"
    print("self-test ok")
    return 0
