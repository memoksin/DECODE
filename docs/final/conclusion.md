# 6 Conclusion

The prototype can recover fixation intervals from a recorded interview. Whether those intervals let an Interviewer distinguish novice from experienced Developers remains unresolved. The strongest limitation appears even with laboratory eye tracking, before webcam error enters the comparison.

## Critical evaluation

In the team’s leave-one-out evaluation, each reader was excluded from both reference paths. With clean input, the method issued decisions for 34 of 37 readers on LengthOfLast and 26 of 36 on Palindrome. Balanced accuracy among those classified was 59.72% and 51.52%. Counting abstentions as failures reduced these figures to 55.85% and 38.89%. Omitting undecided readers would hide ten missing decisions on Palindrome.

Adding simulated error with a radial median of 1.8° reduced balanced accuracy among decided cases to 57.53% and 48.33%, respectively. The 30 repetitions per condition reuse the same readers. Independent coordinate noise cannot reproduce tracking loss or sustained drift. These results do not establish accuracy on webcam recordings.

A 35.6-second MiroTalk recording yielded 1,069 gaze samples and 123 fixations. In two separate calibrated target sessions, STA-DS accepted 188 of 192 and 205 of 219 fixations after screen filtering. File compatibility alone says little about location accuracy. With one initial calibration, one reader hit 16 of 16 cells while stationary and 31 of 64 in four later poses. Time and posture varied together.

## Semester retrospective

Keeping the recording, target log and gaze estimates separate let us replay calibration choices without recording anyone again. Our initial full-screen tests made it easy to overlook the smaller size of a code panel. Comparing implementations also revealed that they handle consecutive visits to the same cell differently. We need a shared rule before comparing results across pipelines.

## Work for CNG 492

Fix the panel geometry and repeat-handling rule, then compare STA with a simple baseline on unseen readers. Record coverage and errors for each group. With consent, pair stationary and moving trials at matched times and repeat them with and without glasses. Finally, test actual code reading and measure video processing separately from request-to-report time. Until then, the prototype cannot support individual hiring decisions.
