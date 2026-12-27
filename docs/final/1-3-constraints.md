## 1.3 Identification of Constraints

This section lists the limits that shaped DECODE and the design decision that follows from each one. The requirements in Section 2.6 turn these decisions into testable rules, and Section 2.6.6 shows which of them the December 2026 prototype already meets.

| **Constraint** | **Limit** | **Effect on the design** |
|---|---|---|
| Economic | Four students with 952 hours; no eye tracker for each Developer | Ordinary webcam, open-source platform, public dataset |
| Environmental | Gaze analysis takes about 6 minutes of computing per recorded minute | No new hardware; one analysis per session; trending paths built once |
| Social | Developers differ in equipment, eyesight and reading habits | Interview continues without DECODE; result comes with a warning when it is unreliable |
| Political | Data protection law (GDPR, KVKK); rules of video platforms | Self-hosted server; only necessary data is kept |
| Ethical | Face video is personal data; the result concerns a job applicant | Consent first, video deleted, no hiring decision |
| Health and safety | Calibration and reading need a still head and add load to an interview | About 26 seconds of dots before reading; no device on the body |
| Manufacturability | No physical product; the software must be installed and copied easily | Browser only for the users; one server to set up |
| Sustainability | The platform, the models and the snippets will change | Fixed versions, replaceable steps, saved trending paths |

Table: Constraints and their effect on the design

### 1.3.1 Economic

- **Effort:** The team capacity is 952 hours over two semesters (Section 3.5). We therefore reuse MiroTalk SFU for the video call and existing gaze models, and write only the parts that are new.
- **Hardware:** A company cannot send an eye tracker to every Developer. DECODE uses the webcam that the Developer already has (at least 720p, 30 fps). The price is accuracy: webcam gaze is less precise, so we use nine large AOIs instead of code lines.
- **Licences:** MiroTalk SFU is under AGPL-3.0, so our changes to it must stay open source. The weights of the gaze model in the prototype (gaze-nc) allow non-commercial use only. A commercial product would need another model or a different licence.

### 1.3.2 Environmental

- **Computing:** The gaze analysis needs about 6 minutes for each recorded minute on an Apple M4 Max CPU. This time depends on the machine. We did not measure energy use.
- **Design response:** Each recording is analysed once, after the session. The trending paths are built once per snippet and then reused. The analysis does not need a graphics card, so existing computers are enough.

### 1.3.3 Social

- **Equal treatment:** Glasses, lighting, the camera and head movement can change the gaze error, and none of them says anything about experience. The report therefore shows the calibration error and marks a result as unreliable when the error is too high. We have not yet compared recordings with and without glasses.
- **Reference group:** The trending paths come from participants of one study (Peitek et al., 2022). People who learned to read code in another way may not resemble either path. DECODE cannot detect this.
- **Free choice:** A Developer can decline the analysis, and the interview then continues as a normal video call.

### 1.3.4 Political

- **Law:** GDPR and KVKK limit how personal data is collected and kept. DECODE therefore asks for explicit consent and keeps only the data that the result needs.
- **Platform rules:** The owner of a commercial video platform decides who can access the video. We could not build on Google Meet for this reason. With our own MiroTalk SFU server, the company that runs DECODE controls the access and decides where the data is stored.

### 1.3.5 Ethical

- **Privacy:** A video of the face is personal data under GDPR and KVKK. The camera recording starts only after the Developer accepts the consent text. It has no sound, and it is deleted after the analysis. Gaze points, the scanpath and the result are kept, and the consent text says so.
- **Risk of a wrong class:** A wrong class could harm a job applicant. In our tests on two snippets, STA was not significantly better than chance (Section 6.1). The class must therefore not be used to judge a real applicant at this stage. The report states that it is extra insight and not a hiring decision.
- **Meaning of the class:** "Novice" and "experienced" describe similarity to the reading order of a group. They do not measure skill.

### 1.3.6 Health and safety

- **Physical safety:** DECODE uses only a screen and a webcam. Nothing is worn on the body, and DECODE does not use an infrared eye tracker.
- **Stress:** Eye movements in technical interviews have been linked to stress (Behroozi & Parnin, 2018), so DECODE should add as little load as possible. The 13 dots before reading are shown for 2 seconds each, 26 seconds in total, and four more dots follow the reading. The Developer does not see gaze points, the grid or a result during the session.
- **Comfort:** The head should stay still during calibration and reading. This is one more reason to keep the calibration short.

### 1.3.7 Manufacturability

- **No physical product:** DECODE is software, so nothing is manufactured. The matching limit is how easily it can be installed for a new company.
- **Users:** The Developer and the Interviewer need only a browser.
- **Server:** One server runs the call and the analysis. In the prototype it is set up by hand, and the gaze model weights are downloaded separately.

### 1.3.8 Sustainability

- **Maintenance:** MiroTalk SFU changes often. We stay on one version (2.8.68) and keep our changes small and separate.
- **Replaceable parts:** Gaze estimation, fixation detection, AOI mapping and classification are separate steps. When a better gaze model appears, only one step changes.
- **New snippets:** Each snippet needs its own pair of trending paths, built from recorded readers of both groups. The number of usable snippets therefore depends on public datasets.
