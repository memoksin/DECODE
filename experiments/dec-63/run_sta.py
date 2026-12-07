"""Run STA-DS (participant-based) on one input file, print the trending path.

Usage: python3 run_sta.py <sta-ds-custom-participantbased.py> <input.tsv>
The upstream script hard-codes its data file and maps AOI letters to an unrelated
nursing study, so we load it as a module and override both; the algorithm is unchanged.
"""

import copy
import importlib.util
import sys


def load_sta_module(script_path):
    """Import the upstream STA-DS script as a module."""
    spec = importlib.util.spec_from_file_location("stads", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def result_sort_key(result):
    """Sort key: highest median similarity first, ties broken by the higher tolerance level."""
    _, similarity, tolerance_level = result
    return similarity[0], tolerance_level


def main():
    """Try every tolerance level, print the trending path of the best one."""
    script_path, data_path = sys.argv[1], sys.argv[2]
    stads = load_sta_module(script_path)

    sequences = stads.getPaths(data_path)
    strings = stads.getStringSequences(sequences)
    results = []
    for percent in range(int(stads.minToleranceLevelForOptimisation * 100), 100):
        tolerance_level = percent / 100
        trending_path = stads.STA(copy.deepcopy(sequences), tolerance_level)
        similarity = stads.computeSimilarity(strings, trending_path)
        results.append([trending_path, similarity, tolerance_level])
    results.sort(key=result_sort_key, reverse=True)
    path, similarity, tolerance_level = results[0]
    print("input:", data_path)
    print("individual paths:", strings)
    print("trending path:", "".join(path))
    print(f"tolerance level: {tolerance_level:.2f}")
    print(
        f"similarity to individual paths (%): median {similarity[0]:.2f}, mean {similarity[1]:.2f}, "
        f"min {similarity[3]:.2f}, max {similarity[4]:.2f}"
    )


if __name__ == "__main__":
    main()
