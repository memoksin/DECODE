# 6 Conclusion

DECODE asked whether the order in which one person reads code, recorded with a webcam, shows whether that person is novice or experienced. After one semester, we can process a webcam recording into fixations and an AOI sequence, and we can build and test the STA classifier on public eye-tracking data. The present evidence does not show that the classifier separates the two groups better than chance.

## 6.1 Critical evaluation

**Classification.** We tested the classifier on two Java snippets with reference eye-tracking data (Peitek et al., 2022): LengthOfLast with 36 programmers (19 experienced, 17 novice) and InsertSort with 34 (18 experienced, 16 novice). Each person was left out of both trending paths before being classified, and the tolerance level of each path was chosen from the remaining readers only.

We compared STA with two simple methods that use the same fixations, the same grid and the same split. The first compares the share of time spent in each cell and ignores the order. The second compares how often the gaze moves forward in reading order. Fixations outside the code image are dropped, which is the rule we use for now. Because many of them lie just above the image, we also ran every method with these counted in the top row (up to 100 px).

| **Method** | **LengthOfLast, dropped** | **LengthOfLast, top row** | **InsertSort, dropped** | **InsertSort, top row** |
|---|---|---|---|---|
| STA | 18 of 36 (p = 1.000) | 16 of 36 (p = 0.618) | 15 of 34 (p = 0.608) | 18 of 34 (p = 0.864) |
| Time per cell | 17 of 36 (p = 0.868) | 20 of 36 (p = 0.618) | 11 of 34 (p = 0.058) | 6 of 34 (p < 0.001) |
| Forward moves | 18 of 36 (p = 1.000) | 11 of 36 (p = 0.029) | 20 of 34 (p = 0.392) | 19 of 34 (p = 0.608) |

Table: Correctly classified readers with a 3×3 AOI grid (two-sided exact binomial test against 50%; undecided readers count as incorrect, and two readers were undecided for STA on InsertSort with dropped fixations)

No method is significantly better than chance. The small p-values in the table belong to results below chance, which show no useful signal. STA does not differ consistently from the simple methods: the only significant difference (exact McNemar test, p = 0.008) is against a method that was far below chance.

The STA result also depends strongly on small changes in the input. We moved the start of the code window by up to 0.5 s. Over both rules, STA then classified 12 to 24 of 36 readers correctly on LengthOfLast (time per cell 17 to 21, forward moves 4 to 21) and 9 to 21 of 34 on InsertSort (time per cell 5 to 12, forward moves 17 to 23). In the same way, a rounding correction in our fixation detection changed 9 of about 7,800 fixations and lowered the STA result under the first rule from 25 to 18. A single STA accuracy value from this data must therefore not be read as evidence that STA works or fails. Eraslan et al. (2020) reported an accuracy of about 60% for STA on a different task, autism detection on web pages.

**Webcam accuracy.** In a target test with one person, L2CS-Net had a median error of 0.9° and MediaPipe 3.4°, so we use L2CS-Net. At fixation level, the median error was 1.8° and 2.2° in two recordings of a second person. A cell of a full-screen 3×3 grid is about 11° × 6°, so an error of this size moves a fixation to a neighbouring cell only near a cell border.

Head movement is a larger problem. In a later recording, all 16 targets fell in the correct cell while the head was still, but only 32 of 64 did after the person leaned, moved closer, moved away or turned. Adding the head position to the calibration gave 33 of 64, which is not an improvement by the rule we fixed before the recording.

**Processing time.** L2CS-Net needed 232 ms per frame on an Apple M4 Max and 745 ms on an Intel Core i7-1355U, both on the CPU. These times depend on the machine. A 30-minute recording would take about 3.5 and 11.2 hours at these speeds. This step runs before the 60-second limit of PR-03 starts, but it is too slow for a report soon after the interview.

**Limits of this evaluation.** The results cover only two snippets, and their input came from a laboratory eye tracker, not from a webcam. The webcam tests had one person each and used targets, not code. The parts of the prototype work separately and are not yet connected from the interview to the report. For these reasons, DECODE must not be used to judge an individual Developer at this stage.

## 6.2 Retrospective of the semester

**What went well**

- We tested each step of the analysis separately. This showed early that MediaPipe was not accurate enough and that head movement matters more than the choice of calibration method.
- Changing the platform from Google Meet to our own MiroTalk SFU copy gave us direct access to the webcam: the browser records the camera itself, so the compression of the video call does not affect the gaze data.
- We wrote notes for the first four supervisor meetings and turned them into tasks, so most decisions can be traced to a meeting.

**What did not go well**

- We first planned to use code blocks as AOIs and changed to a 3×3 grid after the fourth meeting. The requirements and the design had to be corrected.
- The real dataset was converted only in December, so the classification results came only in the last two weeks. The comparison with simple methods came even later, and little time was left for more snippets.
- We measured webcam accuracy on the full screen first. The code panel is smaller, so those early results were too optimistic for code reading.

**What we will change**

- We will run the complete chain on a small real sample first, and improve the parts afterwards.
- We will fix the decision rules, such as the handling of fixations outside the code, before we look at the results, and check every result with slightly different settings.

## 6.3 Future work

In CNG 492 we plan to:

1. Connect consent, calibration, recording, analysis and report in one session.
2. Find out why the STA result changes with small timing differences, and test STA and the simple methods on more snippets.
3. Record code-reading sessions with several Developers by webcam, with their consent, and measure how much accuracy is lost compared with the reference data.
4. Repeat the calibration test with and without glasses, and warn the Interviewer when the head has moved too far.
5. Shorten the gaze processing time with a GPU and by searching for the face in fewer frames.
6. Evaluate the usability requirements (UR-01 to UR-03) with Interviewers.

If STA does not outperform the simple methods on unseen readers, we will report this as the answer to our research question and not present the class as a reliable result.
