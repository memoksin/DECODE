## 2.6 Software System Attributes

Each requirement has a justification. The table at the end shows what the December 2026 prototype already does. DECODE is a proof of concept on one server, so the targets fit a small number of planned interviews, not a public service.

### 2.6.1 Reliability

**RE-01 (Recording safety):** The webcam recording shall be uploaded in parts of about 4 seconds while the Developer reads. If the Developer's connection breaks, the recording shall stop and the parts already received shall be deleted.  
Justification: Small parts keep the end of the session short, because only the last part is still missing. An unfinished recording has no validation points after reading, so its result could not be trusted, and there is no reason to keep the Developer's face.

**RE-02 (Quality warning):** The system shall mark a result as unreliable when the calibration error is above the threshold or the page was hidden during reading, and show the reason in the report. The report shall also show the share of frames in which a face was found.  
Justification: A wrong gaze position gives a wrong scanpath, and the Interviewer cannot see this from the class alone. The threshold will be fixed after tests with more people. We have no tested limit for the share of frames, so it is shown without a verdict.

**RE-03 (Repeatable result):** The same recording, analysed with the same software versions, shall give the same class on every run and every computer.  
Justification: An older rule for the shortest fixation gave 7,790 fixations for LengthOfLast, and the current rule gives 7,799. This small difference changed the trending paths from 104 and 43 cells to 78 and 53. A result can only be checked when the software version is known.

**RE-04 (No lost result):** The system shall store the result before it deletes the video, within the limit of SE-02. If the report e-mail fails, the system shall send it again at least three times and keep the stored result.  
Justification: The analysis takes hours, and after the video is deleted it cannot be repeated.

**RE-05 (Short reading):** The system shall not show a class when the reading sequence is shorter than the shorter of the two trending paths.  
Justification: A short sequence is close to the shorter path only because of its length. In a test with an earlier version of the paths, all 36 reference readers were labelled novice when only their first 10 cell visits were used, although 19 of them are experienced.

### 2.6.2 Availability

**AV-01 (Planned interviews):** The server shall be reachable for at least 95% of the planned interview sessions.  
Justification: Interviews have a fixed time, so the server matters at these times and not all day. We run one server without a backup, so a higher target would not be realistic. A missed session can be planned again.

**AV-02 (Interview first):** The video call shall continue when the Developer declines consent, when calibration fails or when the analysis stops with an error.  
Justification: The interview is the main purpose of the meeting, and DECODE only adds information to it.

**AV-03 (Separate analysis):** The gaze analysis shall run after the session as a separate job and shall not slow down a call on the same server.  
Justification: The gaze analysis takes about 6 minutes for each recorded minute on an Apple M4 Max CPU, so another interview can start before it ends.

**AV-04 (Interviewer present):** When the Interviewer leaves on purpose, the meeting shall close for everyone. When the Interviewer's connection breaks, the recording shall stop at once, and the meeting shall close if the same person does not return within 30 seconds.  
Justification: Only the Interviewer can end the reading. Without them the Developer would be recorded with nobody in control.

### 2.6.3 Security

**SE-01 (Consent before camera):** The system shall open the camera for its recording only after the Developer accepts the consent text. If the Developer declines, nothing shall be recorded.  
Justification: Face and eye images are personal data under GDPR and KVKK, so recording needs explicit consent.

**SE-02 (Minimum data):** The video of an interview shall be deleted after the result is stored, and at the latest 90 minutes after the recording ends, even if the analysis failed or did not finish. It shall never be saved in the database or sent by e-mail. The recording for the analysis shall contain no sound. Only the list of screen events, the gaze points, the scanpath and the result shall be kept.  
Justification: Data that is not kept cannot leak, and a failed analysis must not keep a face on the server. The analysis does not use sound. Test videos of team members are an exception: they may be kept with separate consent, only in the development version.

**SE-03 (Encrypted connection):** All pages and uploads shall use HTTPS. Audio and video in the call shall use the encryption that WebRTC requires (Rescorla, 2021).  
Justification: The upload contains the Developer's face. Browsers also allow camera access only on secure pages.

**SE-04 (Limited access):** Only a signed-in Interviewer shall open a session. The report shall be sent only to the e-mail address stored with that session.  
Justification: The report says something about a person who applies for a job, so nobody else should receive it.

### 2.6.4 Maintainability

**MA-01 (Small fork):** Our MiroTalk SFU fork shall stay on one fixed version, and our changes shall be kept as separate commits.  
Justification: MiroTalk SFU is developed mainly by one author and changes often. A fixed version (2.8.68, commit `363cbe2`) prevents surprises, and small changes are easier to move to a newer version.

**MA-02 (Replaceable steps):** Gaze estimation, fixation detection, AOI mapping and classification shall be separate programs that exchange files in a fixed format.  
Justification: These steps are the research part of the project and change most. We could compare gaze models on the same recordings, and later replace one, because only the gaze step was different.

**MA-03 (Automatic checks):** Every push shall run the code style checks and the self-checks of all analysis scripts, and all of them shall pass.  
Justification: Four people change the code, and a small error in one step changes every later result.

### 2.6.5 Portability

**PO-01 (Browser only):** The Interviewer and the Developer shall need only a current version of Chrome or Edge on a Windows or macOS computer, with no installation.  
Justification: Developers join from their own computers. Phones are not supported, because the 3×3 grid needs a large screen.

**PO-02 (Analysis computer):** The analysis shall run on Windows and macOS without a graphics card. A graphics card may only make it faster.  
Justification: The team uses both systems, and only one of our two test computers has a graphics processor that the model can use. The analysis runs after the session, so it can be slow, but it must not need special hardware.

**PO-03 (Screen size):** AOIs and gaze positions shall be stored relative to the code panel or the screen, not in pixels of one display.  
Justification: Developers have different screens. Relative positions let us compare their scanpaths with trending paths that were recorded on another screen.

### 2.6.6 Status in the prototype

| **Requirement** | **Status** | **Evidence or missing part** |
|---|---|---|
| RE-01 | Met | Tested with the server code: a lost connection deletes the parts; not yet tested on a real network |
| RE-02 | Met | The report shows the calibration error, a warning when the page was hidden, and the share of frames with a face; the 2.0° threshold is provisional |
| RE-03 | Partly | Two computers gave the same 7,799 fixations and the same path lengths for the dataset; not tested for webcam recordings |
| RE-04 | Partly | The report stays on the server when the e-mail fails; each report is sent only once, with no second try |
| RE-05 | Met | A sequence shorter than the shorter path (53 cells for LengthOfLast, 50 for InsertSort) gets no class, and the report gives the reason |
| AV-01 | Not tested | The server has run only locally |
| AV-02 | Partly | Declining stops only the analysis; tested with two participants on one computer and a simulated camera |
| AV-03 | Partly | The analysis starts by itself as a separate process, one at a time; its effect on a call was not measured |
| AV-04 | Partly | Tested with two browsers on one computer: the meeting closes, or waits 30 seconds after a lost connection. When the network fails silently, the recording goes on until the server notices it |
| SE-01 | Met | The camera for the recording is opened only after *Accept* |
| SE-02 | Met | The video has no sound. It is deleted after a successful analysis, and after 90 minutes when the analysis fails, is switched off or the server restarts; tested with a simulated clock |
| SE-03 | Not tested | Needs the server with a certificate |
| SE-04 | Partly | Only the browser that opened the meeting gets the Interviewer role, and the report goes only to the address given for the session; signing in is not set up |
| MA-01 | Met | Version 2.8.68; without tests, five files changed or added, 210 lines added and 21 removed |
| MA-02 | Met | Each step is a separate Python module with CSV or JSON files |
| MA-03 | Met | GitHub runs the checks on every push |
| PO-01 | Partly | Chrome was tested on Windows 11 and macOS 27; Edge was not |
| PO-02 | Partly | The gaze model runs on the CPU and was tested on an Apple M4 Max (macOS 27); not yet on Windows |
| PO-03 | Met | Positions are stored as percentages |

Table: Software system attributes in the prototype on 28 December 2026
