### 4.2.1 Activity Diagrams

The process view shows how the system is composed of interacting processes. Three activity diagrams cover the critical flows only: gaze calibration, recording during the interview, and the analysis after the session. The diagrams use lowercase "interviewer" for the Interviewer.

#### Activity 1: Gaze Calibration

![Activity diagram 1: gaze calibration](diagrams/activity-1-calibration.png)

**Design rationale.** The gaze model is fitted to each Developer before the code is shown. Four separate validation points measure the error. If the error is too high, calibration is repeated a limited number of times. If it still fails, the Interviewer is warned that the result may be unreliable.

#### Activity 2: Interview Recording

![Activity diagram 2: interview recording](diagrams/activity-2-recording.png)

**Design rationale.** Nothing is recorded without consent. Recording starts right after consent, because the analysis needs the calibration frames too. The recording is uploaded in 4-second parts while the session runs, so only the last part is still missing when the reading ends. The validation points are shown again after reading to measure how much the gaze estimate has drifted. The Interviewer is then told that the report will come by e-mail, and the analysis starts.

#### Activity 3: Gaze Analysis

![Activity diagram 3: gaze analysis](diagrams/activity-3-analysis.png)

**Design rationale.** The analysis runs after the session, step by step from video frames to a scanpath. The scanpath is compared with the novice and experienced paths in parallel. The more similar class is chosen, and a high calibration error marks the result as unreliable. The video is deleted once the result is stored, and the Interviewer receives a PDF report by e-mail.

The December prototype runs these flows inside the MiroTalk call: the Interviewer ends the reading, and the analysis, the PDF report, the e-mail and the deletion of the video are automatic. One step is different. The gaze model is too slow to run during the interview, so the calibration error is measured in the analysis after the session. The prototype can therefore mark a result as unreliable, but it cannot repeat the calibration by itself.
