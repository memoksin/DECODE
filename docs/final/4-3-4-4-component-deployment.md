## 4.3 Development View and 4.4 Physical View

The development view shows how the software is divided into components. The physical view shows on which computer each component runs. The template allows one diagram for both. The diagram labels the Developer as "Candidate".

![Component and deployment diagram](diagrams/component-deployment.png)

**Design rationale**

- **Browser only for the users.** The Developer and the Interviewer install nothing. The Candidate Screen, the Interviewer Screen and the MiroTalk Client run in the browser.
- **MiroTalk receives the video.** The Webcam Recorder uploads the recording to MiroTalk SFU, because MiroTalk already has an upload function. We did not write a second one.
- **The Session Controller connects the parts.** It serves both screens, starts the analysis and the report, and deletes the video recording. The other components do not need to know the order of the steps.
- **The analysis is separate.** The Analysis Service runs after the session, so another gaze model can be used without changing the call.
- **The report leaves by e-mail.** The Report Controller creates the PDF report and gives it to an external mail server. There is no report screen, because the analysis can take hours.

In the December prototype, the Session Controller and the Report Controller are in one server module, and results are stored as files. The database is part of the design and is not built yet.
