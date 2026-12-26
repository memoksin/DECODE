"""Self-checks for batch_fixations."""

import numpy as np
import peitek
from batch_fixations import HERE, developer_id, fixation_rows, format_qc, process, quality_flags, sample_quality


def self_test() -> int:
    """Check the quality numbers, the flags and the file layout on made-up data (SYNTHETIC)."""
    missing = peitek.MISSING_X
    # snippet 300x200 centred on the 1920x1080 screen: x 810..1110, y 440..640
    window = {
        "time": np.array([0.0, 4.0, 8.0, 12.0]),
        "L_X": np.array([900.0, 900.0, 100.0, missing]),
        "L_Y": np.array([500.0, 500.0, 100.0, missing]),
        "R_X": np.array([900.0, 900.0, 100.0, missing]),
        "R_Y": np.array([500.0, 500.0, 100.0, missing]),
    }
    quality = sample_quality(window, (300, 200))
    assert quality == {"samples": 4, "valid_share": 0.75, "inside_image_share": 2 / 3}

    good = {
        "inside_image_share": 0.99,
        "valid_share": 0.98,
        "fixations_per_s": 2.7,
        "length_minus_reading_s": 0.03,
        "anchor": "end",
        "anchor_disagreement_s": -0.56,
    }
    assert quality_flags(good, 90.7) == []
    bad = dict(good, inside_image_share=0.5, valid_share=0.4, fixations_per_s=0.2, anchor="start")
    assert len(quality_flags(bad, 90.7)) == 3
    assert quality_flags(dict(good, length_minus_reading_s=-5.0), 90.7) == [
        "window length differs from DEC-87 reading time"
    ]
    assert quality_flags(dict(good, anchor_disagreement_s=4.0), 90.7) == ["log anchors disagree"]

    assert developer_id(7) == "P07"
    rows = fixation_rows([{"x": 10.04, "y": 20.0, "duration_ms": 251.6}], "P07", "Code A", "novice")
    assert rows == [
        {"developer": "P07", "code": "Code A", "group": "novice", "x": "10.0", "y": "20.0", "duration_ms": "252"}
    ]
    assert (
        format_qc({"developer": "P07", "valid_share": 0.98765, "anchor_disagreement_s": None})["valid_share"] == "0.988"
    )

    # a Developer without a folder is reported, not an error
    row = process(
        HERE / "no-such-folder", "LengthOfLast", {"number": 99, "group": "novice", "reading_s": 60.0}, "Code A"
    )[1]
    assert row["status"] == "folder not downloaded"
    print("self-test ok")
    return 0
