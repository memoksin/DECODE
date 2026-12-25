## 2.6 Software System Attributes

Each requirement has a justification. The table at the end shows what the December 2026 prototype already does. DECODE is a proof of concept on one server, so the targets fit a small number of planned interviews, not a public service.

### 2.6.1 Reliability

**RE-01 (Recording safety):** The webcam recording shall be uploaded in parts of about 4 seconds while the Developer reads. If the connection breaks, the parts already received shall stay on the server.  
Justification: A Developer reads the code once, and a second reading is no longer a first reading. A single upload at the end could lose the whole recording.

**RE-02 (Quality warning):** The system shall mark a result as unreliable when the calibration error is above the threshold, and show the reason in the report.  
Justification: A wrong gaze position gives a wrong scanpath, and the Interviewer cannot see this from the class alone. The threshold will be fixed after tests with more people.

**RE-03 (Repeatable result):** The same recording, analysed with the same software versions, shall give the same class on every run and every computer.  
Justification: Two of our runs on different computers differed by 9 of about 7,800 fixations, and one STA result changed from 21 to 15 correct readers of 36 (Section 6.1). A result that depends on the computer cannot be trusted.

**RE-04 (No lost result):** The system shall delete the video only after the result is stored. If the report e-mail fails, the system shall send it again at least three times and keep the stored result.  
Justification: The analysis takes hours, and after the video is deleted it cannot be repeated.

### 2.6.2 Availability

**AV-01 (Planned interviews):** The server shall be reachable for at least 95% of the planned interview sessions.  
Justification: Interviews have a fixed time, so the server matters at these times and not all day. We run one server without a backup, so a higher target would not be realistic. A missed session can be planned again.

**AV-02 (Interview first):** The video call shall continue when the Developer declines consent, when calibration fails or when the analysis stops with an error.  
Justification: The interview is the main purpose of the meeting, and DECODE only adds information to it.

**AV-03 (Separate analysis):** The gaze analysis shall run after the session as a separate job and shall not slow down a call on the same server.  
Justification: The gaze analysis of a 30-minute recording takes about 3.5 hours on an Apple M4 Max CPU, so another interview can start before it ends.

### 2.6.3 Security

**SE-01 (Consent before camera):** The system shall request the camera only after the Developer accepts the consent text. If the Developer declines, nothing shall be recorded.  
Justification: Face and eye images are personal data under GDPR and KVKK, so recording needs explicit consent.

**SE-02 (Minimum data):** The video shall be deleted after the result is stored, and shall never be saved in the database or sent by e-mail. The recording for the analysis shall contain no sound. Only the gaze points, the scanpath and the result shall be kept.  
Justification: Data that is not kept cannot leak. The analysis does not use sound.

**SE-03 (Encrypted connection):** All pages and uploads shall use HTTPS. Audio and video in the call shall use the encryption that WebRTC requires (Rescorla, 2021).  
Justification: The upload contains the Developer's face. Browsers also allow camera access only on secure pages.

**SE-04 (Limited access):** Only a signed-in Interviewer shall open a session. The report shall be sent only to the e-mail address stored with that session.  
Justification: The report says something about a person who applies for a job, so nobody else should receive it.

### 2.6.4 Maintainability

**MA-01 (Small fork):** Our MiroTalk SFU fork shall stay on one fixed version, and our changes shall be kept as separate commits.  
Justification: MiroTalk SFU is developed mainly by one author and changes often. A fixed version (2.8.68, commit `363cbe2`) prevents surprises, and small changes are easier to move to a newer version.

**MA-02 (Replaceable steps):** Gaze estimation, fixation detection, AOI mapping and classification shall be separate programs that exchange files in a fixed format.  
Justification: These steps are the research part of the project and change most. We could compare MediaPipe with L2CS-Net on the same recording because only the gaze step was different.

**MA-03 (Automatic checks):** Every push shall run the code style checks and the self-checks of all analysis scripts, and all of them shall pass.  
Justification: Four people change the code, and a small error in one step changes every later result.

### 2.6.5 Portability

**PO-01 (Browser only):** The Interviewer and the Developer shall need only a current version of Chrome or Edge on a Windows or macOS computer, with no installation.  
Justification: Developers join from their own computers. Phones are not supported, because the 3×3 grid needs a large screen.

**PO-02 (Analysis computer):** The analysis shall run on Windows and macOS without a graphics card. A graphics card may only make it faster.  
Justification: The team uses both systems, and only one of our two test computers has a graphics processor that the model can use. On the M4 Max, using it reduces the 3.5 hours to about 70 minutes.

**PO-03 (Screen size):** AOIs and gaze positions shall be stored relative to the code panel or the screen, not in pixels of one display.  
Justification: Developers have different screens. Relative positions let us compare their scanpaths with trending paths that were recorded on another screen.

### 2.6.6 Status in the prototype

| **Requirement** | **Status** | **Evidence or missing part** |
|---|---|---|
| RE-01 | Partly | A 12-second test upload arrived complete; a broken connection was not tested |
| RE-02 | Partly | The calibration screen shows a warning, but its error value is still simulated |
| RE-03 | Not met | Runs on two computers gave different fixations; the reason is not known yet |
| RE-04 | Not built | Needs the report and e-mail steps |
| AV-01 | Not tested | The server has run only locally |
| AV-02 | Partly | Declining consent stops only the analysis; not yet tested in a call |
| AV-03 | Partly | The analysis runs as separate scripts; not yet started from the server |
| SE-01 | Met | The camera is requested only after *Accept* |
| SE-02 | Not met | Automatic deletion is not built, and the MiroTalk recording still contains sound |
| SE-03 | Not tested | Needs the server with a certificate |
| SE-04 | Not built | Needs the sign-in setting of MiroTalk and the e-mail step |
| MA-01 | Met | One changed file, 12 lines added and 4 removed |
| MA-02 | Met | Each step is a separate Python script with CSV or TSV files |
| MA-03 | Met | GitHub runs the checks on every push |
| PO-01 | Partly | Chrome was tested on Windows 11 and macOS 27; Edge was not |
| PO-02 | Met | Ran on an Intel Core i7-1355U (Windows 11) and an Apple M4 Max (macOS 27), both on the CPU |
| PO-03 | Met | Positions are stored as percentages |

Table: Software system attributes in the December 2026 prototype
