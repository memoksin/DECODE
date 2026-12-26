"""Self-checks for compare."""

from compare import UNDECIDED, classify, edit_distance, similarity


def self_test() -> int:
    """Check the distance, the similarity and the decision rule."""
    assert edit_distance("", "ABC") == 3
    assert edit_distance("ABC", "ABC") == 0
    assert edit_distance("ABC", "AXC") == 1
    assert edit_distance("AEHI", "AEHEI") == 1
    assert edit_distance("ABCD", "BCDA") == 2
    assert similarity("", "") == 100.0
    assert similarity("AEHI", "AEHEI") == 80.0
    # STA-DS printed min 54.55 and max 72.73 for this path on the DEC-63 synthetic novices
    novices = ["ABCDEFGHI", "ABCADEFGHI", "ABDEFEGHI", "ABCDEFGHGI"]
    scores = [similarity(sequence, "ABDEFGAHEGI") for sequence in novices]
    assert round(min(scores), 2) == 54.55 and round(max(scores), 2) == 72.73, scores
    assert classify("AEHI", "ABCD", "AEHI")[0] == "experienced"
    assert classify("ABCD", "ABCD", "AEHI")[0] == "novice"
    assert classify("A", "AB", "AC")[0] == UNDECIDED
    print("self-test ok")
    return 0
