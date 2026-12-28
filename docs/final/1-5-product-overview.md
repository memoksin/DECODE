## 1.5 Product Overview: updated parts

This file holds only the parts of Section 1.5 that changed with the prototype (DEC-96).

### Context diagram

![Context diagram](diagrams/context-diagram.png)

- **MiroTalk:** DECODE runs inside MiroTalk SFU, an open-source videoconferencing platform. The Developer's webcam is recorded in the browser, uploaded in 4-second parts during the session and deleted after the analysis.
- **Public eye-tracking dataset:** DECODE takes the raw gaze data of novice and experienced programmers. It builds their scanpaths offline and combines them into the two trending paths of each code snippet.

### User interfaces

#### UI-1 Consent

![UI-1 Consent](ui/ui-1-consent.png)

- **Purpose:** Gets the Developer's consent before any recording starts.
- **Primary user:** Developer
- **Relevant requirement / use case:** F2, Give Consent
- **Content and actions:** The panel explains how the video is recorded, uploaded and deleted, and which data is kept. *Accept* becomes active after the box is ticked; it opens the camera, starts the recording and moves to calibration. *Decline* cancels the analysis and nothing is recorded.

#### UI-2 Calibration

![UI-2 Calibration](ui/ui-2-calibration.png)

- **Purpose:** Fits the gaze model to the Developer's camera and screen.
- **Primary user:** Developer
- **Relevant requirement / use case:** F3, Calibrate Gaze
- **Content and actions:** Opens in full screen. Nine blue dots appear one at a time, and the Developer looks at each one. Four purple dots then check the accuracy. If the error is too high, the calibration is repeated. *Restart* starts it again. The gaze model is too slow to run during the interview, so the prototype measures the error in the analysis after the session and cannot ask for a new calibration by itself. The Developer can choose *Calibrate again*.

#### UI-3 Live Session

![UI-3 Live Session](ui/ui-3-live-session.png)

- **Purpose:** Lets the Interviewer follow the session while the Developer reads the code.
- **Primary user:** Interviewer
- **Relevant requirement / use case:** F4, Run Analysis Session (Read Code, Capture Video Streams)
- **Content and actions:** The Developer shares their screen in the call, and the Interviewer watches it. DECODE adds one control: *End analysis* ends the reading, and the report then comes by e-mail. The 3×3 grid is used only in the analysis and is not shown to anyone during the session. The Interviewer selects the code before this screen. A warning appears here only if the Developer's face is not detected. The picture is a design preview. In the prototype, *End analysis* is in a DECODE panel on top of the MiroTalk call, and the face warning is not built yet.

The code image is from Peitek et al. (2022), CC BY-SA 4.0.

#### UI-4 Classification Report (PDF)

![UI-4 Classification Report](ui/ui-4-report.png)

- **Purpose:** Shows the Interviewer the result of one session and how reliable it is.
- **Primary user:** Interviewer
- **Relevant requirement / use case:** F8, View Classification Report
- **Content and actions:** DECODE has no report screen. The report is a one-page PDF that comes by e-mail after the analysis. It shows the predicted class, the similarity to both trending paths and the calibration error. An unreliable result gets a warning with the reasons. The last lines say that the result is extra insight and not a hiring decision. The picture uses demo data.

### Product functions

| **ID** | **Major Function** | **Brief Description** |
|---|---|---|
| F4 | Webcam Recording | Records the Developer's webcam in the browser from consent to the end of reading and uploads it in 4-second parts during the session. |
| F8 | Result Reporting | Sends the Interviewer a PDF report by e-mail with each Developer's predicted class, the similarity to both trending paths and how reliable the result is. |
