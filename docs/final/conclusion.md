# 6 Conclusion

DECODE asked whether the order in which one person reads code, recorded with a webcam, shows whether that person is novice or experienced. After one semester, we can process a webcam recording into fixations and an AOI sequence, and we can build and test the STA classifier on public eye-tracking data. The present evidence does not show that the classifier separates the two groups better than chance.

## 6.1 Critical evaluation

**Classification.** We tested the classifier on one Java snippet (LengthOfLast) with reference eye-tracking data from 36 programmers, 19 experienced and 17 novice (Peitek et al., 2022). Each person was left out of both trending paths before being classified.

We compared STA with two simple methods that use the same fixations, the same grid and the same split. The first compares the share of time spent in each cell and ignores the order. The second compares how often the gaze moves forward in reading order. Some fixations lie above the code image, so we ran every method with two rules for them.

| **Method** | **Fixations above the image dropped** | **Counted in the top row, up to 100 px** | **Range when the time window moves by up to 0.5 s** |
|---|---|---|---|
| STA | 23 and 24 of 36 (p = 0.055) | 21 and 15 of 36 (p = 0.802) | 10 to 27 |
| Time per cell | 17 and 17 of 36 (p = 0.679) | 21 and 20 of 36 (p = 0.395) | 17 to 21 |
| Forward moves | 18 and 18 of 36 (p = 0.703) | 11 and 11 of 36 (p = 0.869) | 4 to 21 |

Table: Correctly classified readers on LengthOfLast with a 3×3 AOI grid, in our first and second run (permutation test on the second run with 2,000 label shuffles; undecided readers count as incorrect; the range covers both rules)

No method is significantly better than chance, and STA does not differ significantly from the simple methods (exact McNemar test on the first run, smallest p = 0.052). The STA result is also unstable. The two runs were made on different computers and differ by 9 of about 7,800 fixations, for a reason we have not found yet, and the STA result under the second rule changed from 21 to 15. Moving the start of the time window by a tenth of a second changes it from 24 to 10 under the first rule. The median over 21 window positions is 19 of 36 under both rules. The time per cell is stable but close to chance. A single STA accuracy value from this data must therefore not be read as evidence that STA works or fails.

An earlier run with a second snippet, Palindrome, also stayed near chance: 14 of the 26 readers who received a decision were classified correctly. We later dropped this snippet because its lines are too wide for the grid. Eraslan et al. (2020) reported an accuracy of about 60% for STA on a different task, autism detection on web pages.

**Webcam accuracy.** In a target test with one person, L2CS-Net had a median error of 0.9° and MediaPipe 3.4°, so we use L2CS-Net. At fixation level, the median error was 1.8° and 2.2° in two recordings of a second person. A cell of a full-screen 3×3 grid is about 11° × 6°, so an error of this size moves a fixation to a neighbouring cell only near a cell border.

Head movement is a larger problem. In a later recording, all 16 targets fell in the correct cell while the head was still, but only 32 of 64 did after the person leaned, moved closer, moved away or turned. Adding the head position to the calibration gave 33 of 64, which is not an improvement by the rule we fixed before the recording.

**Processing time.** L2CS-Net needed 232 ms per frame on an Apple M4 Max and 745 ms on an Intel Core i7-1355U, both on the CPU. These times depend on the machine. A 30-minute recording would take about 3.5 and 11.2 hours at these speeds. This step runs before the 60-second limit of PR-03 starts, but it is too slow for a report soon after the interview.

**Limits of this evaluation.** The main results cover one snippet, and their input came from a laboratory eye tracker, not from a webcam. The webcam tests had one person each and used targets, not code. The parts of the prototype work separately and are not yet connected from the interview to the report. For these reasons, DECODE must not be used to judge an individual Developer at this stage.

## 6.2 Retrospective of the semester

**What went well**

- We tested each step of the analysis separately. This showed early that MediaPipe was not accurate enough and that head movement matters more than the choice of calibration method.
- Changing the platform from Google Meet to our own MiroTalk SFU copy gave us direct access to the webcam: the browser records the camera itself, so the compression of the video call does not affect the gaze data.
- We wrote notes for the first four supervisor meetings and turned them into tasks, so most decisions can be traced to a meeting.

**What did not go well**

- We first planned to use code blocks as AOIs and changed to a 3×3 grid after the fourth meeting. The requirements and the design had to be corrected.
- The real dataset was converted only in December, so the classification results came only in the last two weeks. The comparison with simple methods came even later, and no time was left for more snippets.
- We measured webcam accuracy on the full screen first. The code panel is smaller, so those early results were too optimistic for code reading.

**What we will change**

- We will run the complete chain on a small real sample first, and improve the parts afterwards.
- We will fix the decision rules, such as the handling of fixations outside the code, before we look at the results, and check every result with slightly different settings.

## 6.3 Future work

In CNG 492 we plan to:

1. Connect consent, calibration, recording, analysis and report in one session.
2. Find out why the STA result changes with small timing differences, and test STA and the simple methods on more snippets, starting with InsertSort.
3. Record code-reading sessions with several Developers by webcam, with their consent, and measure how much accuracy is lost compared with the reference data.
4. Repeat the calibration test with and without glasses, and warn the Interviewer when the head has moved too far.
5. Shorten the gaze processing time with a GPU and by searching for the face in fewer frames.
6. Evaluate the usability requirements (UR-01 to UR-03) with Interviewers.

If STA does not outperform the simple methods on unseen readers, we will report this as the answer to our research question and not present the class as a reliable result.
