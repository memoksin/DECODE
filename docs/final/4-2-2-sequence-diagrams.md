### 4.2.2 Sequence Diagrams

Sequence diagrams are given for the two critical use cases: Run Analysis Session and View Classification Report. The lifelines are system components, not classes. The diagrams label the Developer as "Candidate".

#### Sequence 1: Run Analysis Session

![Sequence diagram 1: run analysis session](diagrams/sequence-1-run-analysis-session.png)

| **Use Case** | **Key Actors** | **Main Interactions** |
|---|---|---|
| Run Analysis Session | Interviewer, Developer | The Interviewer starts the analysis and selects the code, the Developer gives consent, calibrates and reads the code, and the system classifies the recording. |

**Design rationale.** The Session Controller is the only component that talks to both screens, so consent is checked in one place. Recording starts right after consent, so it also contains the calibration. The video is uploaded in 4-second parts in parallel with the session, so a broken connection does not lose all of it. The Interviewer does not wait for the analysis: the report comes later by e-mail. The video is deleted after the result is stored.

#### Sequence 2: View Classification Report

**Not ready.** The diagram in `docs/sdd/` still shows only the report screen. It will be redrawn after the team decides whether that screen stays next to the e-mail report (DEC-86).
