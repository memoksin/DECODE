# 6 Conclusion

DECODE asked whether the order in which one person reads code, recorded with a webcam, shows whether that person is novice or experienced. After one semester, we can process a webcam recording into fixations and an AOI sequence, and we can build and test the STA classifier on public eye-tracking data. The present evidence does not show that the classifier separates the two groups better than chance.

## 6.1 Critical evaluation

**Classification.** We tested the classifier on one Java snippet (LengthOfLast) with reference eye-tracking data from 36 programmers, 19 experienced and 17 novice (Peitek et al., 2022). Each person was left out of both trending paths before being classified.

| **Fixations above the code image** | **Experienced correct** | **Novice correct** | **Total correct** | **p against 50%** |
|---|---|---|---|---|
| Dropped | 15 of 19 | 8 of 17 | 23 of 36 (63.9%) | 0.066 |
| Counted in the top row, up to 100 px | 11 of 19 | 10 of 17 | 21 of 36 (58.3%) | 0.203 |

Table: Leave-one-out results on LengthOfLast with a 3×3 AOI grid (one-sided binomial test, 2 undecided readers in each row, counted as incorrect)

Neither result differs significantly from chance. The first rule finds more experienced readers but misses more than half of the novices, so its higher total does not make it the better rule. Our results are close to the accuracy of about 60% that Eraslan et al. (2020) reported for STA on a different task, autism detection on web pages.

**Webcam accuracy.** In a target test with one person, L2CS-Net had a median error of 0.9° and MediaPipe 3.4°, so we use L2CS-Net. At fixation level, the median error was 1.8° and 2.2° in two recordings of a second person. A cell of a full-screen 3×3 grid is about 11° × 6°, so an error of this size moves a fixation to a neighbouring cell only near a cell border.

Head movement is a larger problem. In a later recording, all 16 targets fell in the correct cell while the head was still, but only 32 of 64 did after the person leaned, moved closer, moved away or turned. Adding the head position to the calibration gave 33 of 64, which is not an improvement by the rule we fixed before the recording.

**Processing time.** L2CS-Net needed 232 ms per frame on an Apple M4 Max and 745 ms on an Intel Core i7-1355U, both on the CPU. These times depend on the machine. A 30-minute recording would take about 3.5 and 11.2 hours at these speeds. This step runs before the 60-second limit of PR-03 starts, but it is too slow for a report soon after the interview.

**Limits of this evaluation.** The results above cover one snippet, and its input came from a laboratory eye tracker, not from a webcam. The webcam tests had one person each and used targets, not code. The parts of the prototype work separately and are not yet connected from the interview to the report. For these reasons, DECODE must not be used to judge an individual Developer at this stage.

## 6.2 Retrospective of the semester

**What went well**

- We tested each step of the analysis separately. This showed early that MediaPipe was not accurate enough and that head movement matters more than the choice of calibration method.
- Changing the platform from Google Meet to our own MiroTalk SFU copy gave us direct access to the webcam: the browser records the camera itself, so the compression of the video call does not affect the gaze data.
- Every supervisor meeting has written notes, and each task can be traced to the meeting it came from.

**What did not go well**

- We first planned to use code blocks as AOIs and changed to a 3×3 grid after the fourth meeting. The requirements and the design had to be corrected.
- The real dataset was converted only in December, so the classification results came only in the last two weeks. Little time was left for a baseline and for more snippets.
- We measured webcam accuracy on the full screen first. The code panel is smaller, so those early results were too optimistic for code reading.

**What we will change**

- We will run the complete chain on a small real sample first, and improve the parts afterwards.
- We will fix the decision rules, such as the handling of fixations outside the code, before we look at the results.

## 6.3 Future work

In CNG 492 we plan to:

1. Connect consent, calibration, recording, analysis and report in one session.
2. Test the classifier on more snippets, starting with InsertSort, and compare it with a simple baseline that does not use STA.
3. Record code-reading sessions with several Developers by webcam, with their consent, and measure how much accuracy is lost compared with the reference data.
4. Repeat the calibration test with and without glasses, and warn the Interviewer when the head has moved too far.
5. Shorten the gaze processing time with a GPU and by searching for the face in fewer frames.
6. Evaluate the usability requirements (UR-01 to UR-03) with Interviewers.

If STA does not outperform the baseline on unseen readers, we will report this as the answer to our research question and not present the class as a reliable result.
