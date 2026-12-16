# 5 Project Scheduling

For the CNG 491 supervisors. The Developer reads code during the interview. The Interviewer runs the session and need not work in HR.

## 5.1 Milestones and tasks

### Milestones

| Milestone | Date | Type |
|---|---|---|
| M1 Meeting 1 | 7 Oct | Supervisor meeting |
| M2 Meeting 2 | 21 Oct | Supervisor meeting |
| M3 SRS delivered | 27 Oct | Deliverable |
| M4 Meeting 3 | 4 Nov | Supervisor meeting |
| M5 SRS presentation | 9 Nov | Deliverable |
| M6 Meeting 4 | 19 Nov | Supervisor meeting |
| M7 SDD delivered | 27 Nov | Deliverable |
| M8 SDD slides delivered | 29 Nov | Deliverable |
| M9 Supervisor review | 3 Dec | Meeting |
| M10 Prototype review | 16 Dec | Meeting |
| M11 Progress Evaluation III week starts | 21 Dec | Planned |
| M12 Final report due | 29 Dec | Planned |

### Tasks

| Task | Duration (weeks) | Dependencies | Owner |
|---|---|---|---|
| T1 Proposal papers | 1 | M1 | Mehmet, İrem, Sude, Burcu |
| T2 Team setup (Jira, Google Doc, LaTeX, roles, meeting notes) | 1.5 | M1, M2 | Mehmet |
| T3 Meet capture + gaze libraries | 1 | M1 | Mehmet |
| T4 Video platform choice | 1 | M2 | Burcu, Mehmet |
| T5 Public dataset list | 0.5 | M2 | Sude |
| T6 SRS related work + references | 1 | T1 | Burcu |
| T7 SRS requirements + functions | 1 | T3, T4 | Mehmet, İrem, Sude, Burcu |
| T8 SRS review + slides | 0.5 | T6, T7 | Mehmet, Sude |
| T9 SRS presentation prep | 1 | M4, T5, T6 | Mehmet, Sude, Burcu |
| T10 SRS feedback fixes | 3 | M5 | Burcu, Mehmet |
| T11 Literature surveys + dataset questions | 4 | T1 | Sude, Burcu |
| T12 Gaze test | 1 | T3 | İrem |
| T13 MiroTalk setup + STA tool | 1 | M6, T4 | Mehmet |
| T14 Java code choice + AOI Mapper | 0.5 | M6, T5, T11 | Sude |
| T15 AOI lists | 0.5 | T14 | İrem |
| T16 Trending paths + string matching | 0.5 | T13, T15 | Burcu |
| T17 Calibration UI | 1 | M6 | İrem |
| T18 SDD diagrams and sections | 0.5 | M6, T7 | Mehmet, İrem, Sude |
| T19 SDD 5.1 + 5.2 + glossary + references | 0.5 | M6, T7 | Burcu |
| T20 SDD merge + consistency check | 0.5 | T18, T19 | Mehmet |
| T21 SDD slides | 0.5 | T20 | All |
| T22 Video stream demo preparation | 1.5 | T13, T17 | Mehmet |
| T23 Recording and upload test | 1 | T13 | Mehmet |
| T24 Webcam model comparison | 1 | T3 | İrem |
| T25 Repository checks and coding rules | 0.5 | M9 | Mehmet |
| T26 Java snippets and group definitions | 1 | T14 | Sude |
| T27 Consent, calibration and code view | 1 | T17 | İrem |
| T28 Fixations, AOI export and video demo | 2 | T23 | Mehmet |
| T29 Dataset conversion and STA comparison | 1.5 | T16, T26 | Burcu |
| T30 Head motion and noise tests | 2 | T28 | Mehmet |
| T31 Pilot protocol and dataset documentation | 1 | T26 | Sude |
| T32 Results view and demo rehearsal | 0.5 | T27, M10 | İrem |
| T33 Prototype acceptance review | 0.5 | T27, M10 | Burcu |
| T34 Final report sections and revision | 1.5 | M10 | All |
| T35 Report integration and submission | 0.5 | T34 | Mehmet |

## 5.2 Gantt chart

[Gantt chart](gantt.svg) · [Chart source](gantt.mmd). Bars show estimated calendar windows. Dependencies identify inputs that can be shared before a task ends. The chart retains the SDD baseline through T22. T23–T25 cover Sprint 3 and T26–T35 cover Sprint 4, including work carried over from Sprint 3. M11 marks the start of the evaluation week. The presentation slot is unconfirmed.

Source: submitted SDD §5.1 and Linear cycles 3 and 4, reviewed 16 December 2026. December windows are planning estimates. No completion is implied.
