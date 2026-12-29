## Analysis method

DECODE compares the order in which a Developer reads a code snippet with the typical reading order of novice and of experienced programmers. The same three steps turn the gaze of the dataset readers and of the Developer into a scanpath: fixations, a 3×3 grid and a sequence of cells. The trending paths are built once from the dataset. Each interview only compares a new scanpath with them.

| **Step** | **Input** | **Output** |
|---|---|---|
| 1. Fixation detection | Gaze samples while the code is shown | Fixations with position and duration |
| 2. Mapping to the grid | Fixations and the area of the code | Sequence of cells A to I |
| 3. Trending path (offline) | Sequences of one group of dataset readers | One trending path per group and snippet |
| 4. Classification | Developer's sequence and both trending paths | Novice, experienced or undecided |

**1. Fixations.** We use the dispersion-threshold method I-DT (Salvucci & Goldberg, 2000). A fixation lasts at least 100 ms, and the sum of its horizontal and vertical spread is at most 3°. For the dataset we use the mean of both eyes. For the webcam, the gaze model is first calibrated with nine points, and its output is smoothed with a median filter over five frames before I-DT.

**2. AOI grid.** The code is divided into nine Areas of Interest (AOIs) of equal size in three rows and three columns, named A to I row by row. Each fixation gets the letter of the cell that contains it. A fixation outside the code is dropped. This rule is used for now. A cell can contain parts of several code blocks, so the sequence does not show which statement was read.

**3. Trending paths.** We use Scanpath Trend Analysis (STA) (Eraslan et al., 2016), in a Python 3 version of the tolerance-level code of its first author. STA first names each visit to a cell by its duration rank, so that the longest visit of a reader to cell A is different from the second longest. It keeps the visits that enough readers of a group share, where the tolerance level sets how many are enough. It orders these visits by their position in the individual scanpaths and merges repeated cells. We try tolerance levels from 0% to 100% and keep the path with the highest median similarity to the readers it was built from. Novice and experienced readers get separate paths for each snippet: LengthOfLast (17 novice, 19 experienced) and InsertSort (16 novice, 18 experienced).

**4. Classification.** Repeated cells in the Developer's sequence are merged, so AABA becomes ABA. The similarity to each path is calculated with the Levenshtein distance:

similarity = 100 × (1 − edit distance / length of the longer sequence)

The Developer is assigned to the group with the more similar path. Equal similarity gives "undecided". The report gives no class if the merged sequence is shorter than the shorter trending path. It also marks the result as unreliable if, for example, the gaze error is above 2° or the window size changed after calibration. Both limits on the reading length and the gaze error are provisional.

**Evaluation.** We test the method with leave-one-out: the tested reader is removed from the path of their group, also when the tolerance level is chosen. The results are given in Section 6.1. A similarity percentage is not the probability that the class is correct.

<!-- For Section 7, these two sources are not in the reference list yet:
Levenshtein, V. I. (1966). Binary codes capable of correcting deletions, insertions, and reversals. Soviet Physics Doklady, 10(8), 707–710.
Salvucci, D. D., & Goldberg, J. H. (2000). Identifying fixations and saccades in eye-tracking protocols. In Proceedings of the 2000 Symposium on Eye Tracking Research & Applications (ETRA '00) (pp. 71–78). Association for Computing Machinery. https://doi.org/10.1145/355017.355028
-->
