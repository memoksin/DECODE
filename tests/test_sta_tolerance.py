"""Self-checks for sta_tolerance."""

from sta_tolerance import highest_fidelity, number_fixations, trending_path


def self_test() -> None:
    """Check the ranks, one path worked out by hand and the tolerance choice (SYNTHETIC)."""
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

    scores = {"low": 40.0, "high": 90.0}

    def path_at(percent):
        """A path that changes above 50 percent."""
        return "high" if percent > 50 else "low"

    def similarity_to(path, name):
        """The same similarity for every reader."""
        return scores[path]

    # the best median wins, and among equal medians the higher level
    assert highest_fidelity(path_at, similarity_to, ["R1", "R2"]) == ("high", 100)
    print("self-test ok")
