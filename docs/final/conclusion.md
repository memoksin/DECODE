# 6 Conclusion

For the CNG 491 supervisors, the central question is whether a Developer’s gaze during code reading gives the Interviewer reliable evidence of programming experience. The Interviewer conducts the session and need not work in HR. The current evidence supports recording and processing a session. It does not yet support using an individual classification in a hiring decision.

## Critical evaluation

A 35.6-second MiroTalk recording yielded 1,069 gaze samples and 123 fixations. In two separate calibrated target sessions, 188 of 192 and 205 of 219 fixations fell within the screen. STA-DS read both files. This establishes that the stages exchange data. A fixation can still fall in the wrong code region.

In a single Developer’s target test, the initial stationary round placed all 16 targets in the correct grid cell. The next four rounds, with changes in head position, placed 31 of 64 correctly. Time and pose changed together. A longer stationary control is needed to separate their effects.

Even with reference eye tracking, the result depended on the snippet. We held out each Developer from both group paths and tolerance selection. At a fixed 75-pixel dispersion threshold, STA classified 35 of 37 readers on LengthOfLast and 25 of 36 on Palindrome. Balanced accuracy among those classified was 64.5% and 44.2%, respectively. Counting abstentions as failures reduced these figures to 61.7% and 30.6%. A system that reports only decided cases can hide a substantial share of readers.

## Semester retrospective

Separating video capture, fixation extraction and path comparison let us test each stage before completing the interview interface. Keeping calibration timestamps and raw measurements made it possible to repeat the analysis with only the first calibration round. The main weakness was testing stationary targets before measuring the effect of posture and the smaller code panel. That made early full-screen results a poor guide to performance during code reading.

## Work for CNG 492

We will need paired recordings with and without glasses, repeated stationary checks and code-reading sessions from multiple Developers. We should fix the calibration acceptance rule using development data, then evaluate it on unseen people. The comparison should include a simple baseline, per-group errors and the proportion of sessions with no decision. The integrated prototype should record video-processing time separately from the interval between an analysis request and a ready report.
