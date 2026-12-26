"""DEC-109: bit-parallel edit distance and the DEC-68 similarity built on it."""

from functools import cache


@cache
def edit_distance(first: str, second: str) -> int:
    """Levenshtein distance with bit operations (Myers, 1999; Hyyrö, 2003): one step per letter of `second`."""
    if not first:
        return len(second)
    positions = {}
    for index, letter in enumerate(first):
        positions[letter] = positions.get(letter, 0) | 1 << index
    everything, last = (1 << len(first)) - 1, 1 << (len(first) - 1)
    # bit i tells whether the distance grows (or shrinks) by one between row i and row i + 1
    grows, shrinks, distance = everything, 0, len(first)
    for letter in second:
        match = positions.get(letter, 0)
        diagonal = (((match & grows) + grows) ^ grows) | match | shrinks
        up = shrinks | ~(diagonal | grows) & everything
        down = grows & diagonal
        distance += bool(up & last) - bool(down & last)
        up = up << 1 | 1
        grows = (down << 1 | ~(diagonal | up)) & everything
        shrinks = up & diagonal & everything
    return distance


def similarity(first: str, second: str) -> float:
    """DEC-68 similarity in percent."""
    longest = max(len(first), len(second))
    return 100.0 * (1 - edit_distance(first, second) / longest) if longest else 100.0
