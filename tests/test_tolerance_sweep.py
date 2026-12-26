"""Self-checks for tolerance_sweep."""

from tolerance_sweep import UNDECIDED, Group, decide, selected_result, tolerance_table


def self_test() -> None:
    """Check the whole leave-one-out on two clearly different groups (SYNTHETIC)."""
    experienced = [("A", 200), ("E", 200), ("H", 200)]
    novice = [("C", 200), ("B", 200), ("D", 200)]
    groups = {
        "experienced": Group({"E1": experienced, "E2": experienced, "E3": experienced}),
        "novice": Group({"N1": novice, "N2": novice, "N3": novice}),
    }
    summary = selected_result(groups)
    assert summary["correct"] == {"experienced": 3, "novice": 3}, summary
    assert summary["paths"] == {"experienced": "AEH", "novice": "CBD"}, summary
    assert summary["tolerance_percent"] == {"experienced": 100, "novice": 100}, summary
    assert len(tolerance_table(groups)) == 101
    assert decide("X", {"experienced": "A", "novice": "B"}) == UNDECIDED
    print("self-test ok")
