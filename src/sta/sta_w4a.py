"""DEC-102: similarity and accuracy metrics, ported to Python 3 from the code of the W4A 2020 study.

  sta_w4a.py --test                             self-check (stdlib only)

Source: Eraslan, Yesilada, Yaneva and Harper, Autism_Detection_With_STA.py, CC BY 4.0,
https://doi.org/10.5281/zenodo.3668740 (md5 b413ccad6510acfdf5fc65f0137977b2).

Changes to the original: Python 3, readable names, and input taken from memory. The trending path
itself is built by sta_tolerance.py.
"""

import argparse


def similarity(first: str, second: str) -> float:
    """String-edit similarity of two AOI sequences in percent."""
    previous = list(range(len(second) + 1))
    for row, first_aoi in enumerate(first, start=1):
        current = [row]
        for column, second_aoi in enumerate(second, start=1):
            substitution = previous[column - 1] + (first_aoi != second_aoi)
            current.append(min(substitution, previous[column] + 1, current[column - 1] + 1))
        previous = current
    longest = max(len(first), len(second))
    return 100.0 * (1 - previous[-1] / longest) if longest else 100.0


def group_metrics(results: list[tuple[str, str, str]], group: str) -> list[float]:
    """The seven metrics of the original study for one group, with its zero guards."""
    true_positive = sum(true == group and predicted == group for _, true, predicted in results)
    false_negative = sum(true == group and predicted != group for _, true, predicted in results)
    false_positive = sum(true != group and predicted == group for _, true, predicted in results)
    true_negative = len(results) - true_positive - false_negative - false_positive
    precision = true_positive / (true_positive + false_positive) if true_positive else 0
    recall = true_positive / (true_positive + false_negative) if true_positive else 0
    specificity = true_negative / (true_negative + false_positive) if true_negative else 0
    f_score = 2 * precision * recall / (precision + recall) if precision + recall else 0
    accuracy = (true_positive + true_negative) / len(results) * 100
    return [true_positive, precision, recall, specificity, f_score, accuracy, 100 - accuracy]


def self_test() -> None:
    """Run the standalone checks for sta_w4a."""
    import runpy
    from pathlib import Path

    checks = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tests" / "test_sta_w4a.py"))
    return checks["self_test"]()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true", required=True)
    parser.parse_args()
    self_test()
