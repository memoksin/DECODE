"""Self-checks for sta_w4a."""

from sta_w4a import number_fixations, similarity, trending_path


def self_test() -> None:
    """Check the ranks, one path worked out by hand and the similarity (SYNTHETIC)."""
    numbered = number_fixations([("A", 100), ("A", 100), ("B", 50), ("A", 300), ("B", 50)])
    # the second visit to A is the longest; the two equal visits to B rank the later one first
    assert [visit for visit, _ in numbered] == [("A", 2), ("A", 2), ("B", 2), ("A", 1), ("B", 1)]
    readers = [
        number_fixations([("A", 100), ("B", 100), ("C", 100)]),
        number_fixations([("A", 100), ("C", 100)]),
    ]
    # B was made by one reader only, so it passes although two readers are needed
    assert trending_path(readers, 2.0) == "ABC"
    assert trending_path([number_fixations([("A", 1)]), number_fixations([("B", 1)])], 2.0) == ""
    assert similarity("AEHI", "AEHEI") == 80.0
    print("self-test ok")
