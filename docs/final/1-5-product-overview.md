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
- **Content and actions:** Opens in full screen. Nine blue dots appear one at a time, and the Developer looks at each one. Four purple dots then check the accuracy. If the error is too high, the calibration is repeated. *Restart* starts it again. In the prototype the error value is simulated.

#### UI-3 Live Session

![UI-3 Live Session](ui/ui-3-live-session.png)

- **Purpose:** Lets the Interviewer follow the session while the Developer reads the code.
- **Primary user:** Interviewer
- **Relevant requirement / use case:** F4, Run Analysis Session (Read Code, Capture Video Streams)
- **Content and actions:** The Developer shares their screen in the call, and the Interviewer watches it. DECODE adds one control: *End analysis* ends the reading, and the report then comes by e-mail. The 3×3 grid is used only in the analysis and is not shown to anyone during the session. The Interviewer selects the code before this screen. A warning appears here only if the Developer's face is not detected. This screen is a design and is not connected to a session yet.

The code image is from Peitek et al. (2022), CC BY-SA 4.0.

UI-4 (Classification Report) is still the earlier design in `docs/srs/ui/`. It waits for the team decision on the report screen (DEC-86).

### Product functions

| **ID** | **Major Function** | **Brief Description** |
|---|---|---|
| F4 | Webcam Recording | Records the Developer's webcam in the browser from consent to the end of reading and uploads it in 4-second parts during the session. |
| F8 | Result Reporting | Sends the Interviewer a PDF report by e-mail with each Developer's predicted class, the similarity to both trending paths and how reliable the result is. |
