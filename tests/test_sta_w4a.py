"""Self-checks for sta_w4a."""

from sta_w4a import group_metrics, similarity


def self_test() -> None:
    """Check the similarity and the metrics of one group worked out by hand (SYNTHETIC)."""
    assert similarity("AEHI", "AEHEI") == 80.0
    results = [("E1", "experienced", "experienced"), ("E2", "experienced", "novice"), ("N1", "novice", "novice")]
    true_positive, precision, recall, specificity = group_metrics(results, "experienced")[:4]
    assert (true_positive, precision, recall, specificity) == (1, 1.0, 0.5, 1.0)
    print("self-test ok")
