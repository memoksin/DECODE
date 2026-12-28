## 2.2 Use Cases: updated parts

This file holds only the use cases that changed with the prototype (DEC-96). The report screen was replaced by a PDF report that is sent by e-mail.

### Run Analysis Session

| **Actor Intentions** | **System Responsibility** |
|---|---|
| 1. The Interviewer starts the analysis for a Developer who joined the session from the link. | |
| | 2. The system asks the Developer for consent (Give Consent). |
| 3. The Developer accepts. | |
| | 4. The system starts recording the webcam in the Developer's browser, uploads it in 4-second parts (Capture Video Streams) and shows calibration points one by one (Calibrate Gaze). |
| 5. The Developer looks at each point. | |
| | 6. The system fits the gaze model, measures the error on the validation points and accepts it if it is within the threshold. |
| | 7. The system shows the code that the Interviewer selected. |
| 8. The Developer reads the code (Read Code). The Interviewer watches the Developer's shared screen. | |
| 9. The Interviewer ends the analysis. | |
| | 10. The system shows the validation points again, stops the recording and tells the Interviewer that the report will come by e-mail. |
| | 11. The system analyses the recording (Analyze Gaze on Code): it maps the gaze to the cells of the 3×3 grid, builds the scanpath and picks the more similar trending path. |
| | 12. The system stores the result, deletes the video and sends the Interviewer a PDF report by e-mail. |

**Alternative courses**

- Step 3: The Developer declines, so the analysis is cancelled and nothing is recorded.
- Step 6: The calibration error is above the threshold, so the system repeats calibration from Step 4 (at most N times), then warns that the result may be unreliable.
- Step 8: The Developer's face is not detected, so the system warns the Interviewer.

### View Classification Report

| **Actor Intentions** | **System Responsibility** |
|---|---|
| | 1. The system finds the stored result when the analysis is finished. |
| | 2. The system creates a PDF report with the predicted class, the similarity to each trending path and the calibration error. |
| | 3. The system sends the report to the e-mail address that the Interviewer entered for the session. |
| | 4. The system tells the Interviewer in the call that the report was sent, if the call is still open. |
| 5. The Interviewer opens the PDF report from the e-mail. | |

**Alternative courses**

- Step 1: The analysis failed, so there is no report and the system tells the Interviewer.
- Step 2: The calibration error is above the threshold or could not be measured, so the report marks the result as unreliable and shows the reason.
- Step 2: The reading is too short to compare with the trending paths, so the report shows no class.
- Step 3: The mail server does not accept the report, so the report stays on the server and the system tells the Interviewer.

### Other use cases

| **Use Case** | **Actor** | **One Sentence Description** |
|---|---|---|
| Capture Video Streams | MiroTalk | Our MiroTalk fork records the Developer's webcam in the browser and uploads it in 4-second parts during the session (steps 4 to 10). |
