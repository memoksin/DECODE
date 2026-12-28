### 4.2.2 Sequence Diagrams

Sequence diagrams are given for the two critical use cases: Run Analysis Session and View Classification Report. The lifelines are system components, not classes. The diagrams label the Developer as "Candidate".

#### Sequence 1: Run Analysis Session

![Sequence diagram 1: run analysis session](diagrams/sequence-1-run-analysis-session.png)

| **Use Case** | **Key Actors** | **Main Interactions** |
|---|---|---|
| Run Analysis Session | Interviewer, Developer | The Interviewer starts the analysis and selects the code, the Developer gives consent, calibrates and reads the code, and the system classifies the recording. |

**Design rationale.** The Session Controller is the only component that talks to both screens, so consent is checked in one place. Recording starts right after consent, so it also contains the calibration. The Candidate Screen uploads the video to MiroTalk SFU in 4-second parts in parallel with the session, because MiroTalk already has an upload function for recordings. The Interviewer does not wait for the analysis: the report comes later by e-mail. The video is deleted after the result is stored.

The December prototype differs from this diagram in three points: the Interviewer selects the code when the analysis starts, the calibration error is measured after the session, and the face warning is not built yet.

#### Sequence 2: View Classification Report

![Sequence diagram 2: view classification report](diagrams/sequence-2-view-report.png)

| **Use Case** | **Key Actors** | **Main Interactions** |
|---|---|---|
| View Classification Report | Interviewer | The system creates a PDF report from the stored result and sends it by e-mail, and the Interviewer opens it. |

**Design rationale.** The analysis can take hours, so the Interviewer does not wait for a screen: the report comes to them by e-mail. The Session Controller starts this step when the analysis is done. The Report Controller is the only component that reads the stored result for the report. A result with a high calibration error is still sent, but with a warning and the reason. If the mail server does not accept the report, it stays on the server and the Interviewer sees this in the call.
