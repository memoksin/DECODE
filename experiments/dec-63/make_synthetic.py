"""Write SYNTHETIC STA-DS input files (hand-made AOI sequences, not real data).

AOIs are cells of a 3x3 grid on the code: 0..8 -> A..I (row by row).
STA-DS reads column 0 = participant, 5 = fixation duration (ms), 6 = AOI index,
and filter columns 15-24 (all 0 here = no filtering).
"""

GROUPS = {
    # novice: line-by-line reading, top to bottom, with re-reading
    "novice": {
        "N1": "ABCDEFGHI",
        "N2": "ABCADEFGHI",
        "N3": "ABDEFEGHI",
        "N4": "ABCDEFGHGI",
    },
    # experienced: signature, then jump to the core logic block and the return
    "experienced": {
        "E1": "AEHEI",
        "E2": "AEHI",
        "E3": "ADEHI",
        "E4": "AEHEHI",
    },
}


def rows(sequences):
    """Yield the lines of one STA-DS input file: a header, then one line per fixation."""
    yield "\t".join(f"c{i}" for i in range(25))
    for participant, sequence in sequences.items():
        for position, aoi in enumerate(sequence):
            fields = ["0"] * 25
            fields[0] = participant
            fields[5] = str(200 + 50 * (position % 3))  # fixation duration in ms, cycles 200/250/300
            fields[6] = str(ord(aoi) - ord("A"))
            yield "\t".join(fields)


def main():
    """Write synthetic_<group>.tsv for each group in the current directory."""
    for name, sequences in GROUPS.items():
        with open(f"synthetic_{name}.tsv", "w") as tsv_file:
            tsv_file.write("\n".join(rows(sequences)))  # no trailing newline: STA-DS would read an empty record
        print(f"synthetic_{name}.tsv", len(sequences), "participants")


if __name__ == "__main__":
    main()
