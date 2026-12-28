### 4.2.3 Data Flow Diagrams

The diagrams label the Developer as "Candidate". Context level shows DECODE as one process, level 0 shows its seven processes, and level 1 opens the processes where the data changes form.

![Data flow diagram, context level](../sdd/dfd-context.png)

![Data flow diagram, level 0](../sdd/dfd-level-0.png)

![Data flow diagram, level 1: analysis (3.0, 4.0 and 5.0)](../sdd/dfd-level-1-analysis.png)

![Data flow diagram, level 1: report (6.0)](../sdd/dfd-level-1-report.png)

![Data flow diagram, level 1: offline trending paths (7.0)](../sdd/dfd-level-1-offline.png)

**Design rationale**

- **The report is sent by e-mail.** The analysis runs after the session, because the gaze model needs about 6 minutes for each recorded minute on an Apple M4 Max CPU. The Interviewer therefore does not wait in the application: 6.0 creates a PDF report when the result is ready and sends it to the e-mail address given with the session.
- **The video has one use.** Only 3.0 reads the webcam recording. It is deleted after the analysis, and at the latest 90 minutes after the recording ends. The gaze points (D5), the scanpath and the result (D2) are kept.
- **The public dataset stays offline.** 7.0 runs once before any interview and stores the AOIs (D3) and the trending paths (D4). An interview reads only these two stores.
- **Both sides use the same steps.** Webcam data (4.1, 4.2) and dataset data (7.2, 7.4) pass through fixation detection and mapping to the same 3×3 grid, so the scanpath and the trending paths can be compared.
- **Not every process is opened.** 1.0 and 2.0 have no level-1 diagram, because the activity and sequence diagrams already show their steps.

The prototype creates the PDF report, sends it by e-mail and deletes the video at the latest after 90 minutes. The sending was tested with a local mail server, and on 28 December 2026 a test PDF reached a real inbox. The report of a real interview has not been sent yet.
