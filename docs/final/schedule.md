# 5 Project Scheduling

This section covers the first semester, CNG 491 (7 October to 29 December 2026). The work is organised in four sprints: Sprint 1 (7–27 October), Sprint 2 (28 October–27 November), Sprint 3 (27 November–8 December) and Sprint 4 (9–29 December).

## 5.1 Milestones and Tasks

Milestones are dates set by the course or agreed with the supervisors.

| **Milestone** | **Date** | **Type** |
|---|---|---|
| M1 Meeting 1 | 7 Oct | Supervisor meeting |
| M2 Meeting 2 | 21 Oct | Supervisor meeting |
| M3 SRS delivered | 27 Oct | Deliverable |
| M4 Meeting 3 | 4 Nov | Supervisor meeting |
| M5 SRS presentation | 9 Nov | Deliverable |
| M6 Meeting 4 | 19 Nov | Supervisor meeting |
| M7 SDD delivered | 27 Nov | Deliverable |
| M8 SDD slides delivered | 29 Nov | Deliverable |
| M9 Meeting 5 | 3 Dec | Supervisor meeting |
| M10 Meeting 6 | 16 Dec | Supervisor meeting |
| M11 Meeting 7 | 23 Dec | Supervisor meeting |
| M12 Progress Evaluation III | 28 Dec | Presentation |
| M13 Final report delivered | 29 Dec | Deliverable |

Table: Milestones of the semester

Durations are approximate and given in weeks. A task can start before the task it depends on is fully closed, when the input it needs is ready.

| **Task** | **Dates** | **Duration (weeks)** | **Dependencies** | **Owner** |
|---|---|---|---|---|
| T1 Proposal papers | 13 Oct – 20 Oct | 1 | M1 | All |
| T2 Team setup, roles and meeting notes | 13 Oct – 22 Oct | 1.5 | M1, M2 | Mehmet |
| T3 Video capture and gaze library research | 13 Oct – 20 Oct | 1 | M1 | Mehmet |
| T4 Video platform choice | 21 Oct – 27 Oct | 1 | M2 | Burcu, Mehmet |
| T5 Public dataset list | 23 Oct – 26 Oct | 0.5 | M2 | Sude |
| T6 SRS related work and references | 23 Oct – 27 Oct | 1 | T1 | Burcu |
| T7 SRS requirements and functions | 23 Oct – 27 Oct | 1 | T3, T4 | All |
| T8 SRS review and slides | 26 Oct – 27 Oct | 0.5 | T6, T7 | Mehmet, Sude |
| T9 SRS presentation preparation | 4 Nov – 8 Nov | 1 | M4, T5, T6 | Mehmet, Sude, Burcu |
| T10 SRS feedback fixes | 10 Nov – 26 Nov | 2.5 | M5 | Burcu, Mehmet |
| T11 Literature surveys and dataset questions | 28 Oct – 26 Nov | 4 | T1 | Sude, Burcu |
| T12 Gaze model test (MediaPipe, L2CS-Net) | 18 Nov – 1 Dec | 2 | T3 | İrem |
| T13 MiroTalk setup and STA tool | 19 Nov – 26 Nov | 1 | M6, T4 | Mehmet |
| T14 SDD diagrams and sections | 23 Nov – 27 Nov | 0.5 | M6, T7 | Mehmet, İrem, Sude |
| T15 SDD schedule, glossary and references | 23 Nov – 27 Nov | 0.5 | M6, T7 | Burcu, Mehmet |
| T16 SDD merge and consistency check | 25 Nov – 27 Nov | 0.5 | T14, T15 | Mehmet |
| T17 SDD slides | 27 Nov – 29 Nov | 0.5 | T16 | All |
| T18 Calibration page | 1 Dec – 9 Dec | 1 | M6 | İrem |
| T19 Upload of the webcam recording | 3 Dec – 5 Dec | 0.5 | T13 | Mehmet |
| T20 Repository checks and coding rules | 3 Dec – 6 Dec | 0.5 | M9 | Mehmet |
| T21 Fixations from webcam video | 4 Dec – 9 Dec | 1 | T12, T13 | Mehmet |
| T22 3×3 AOI grid | 5 Dec – 15 Dec | 1.5 | M6 | Burcu |
| T23 Webcam fixations to AOI sequence | 7 Dec – 10 Dec | 0.5 | T21, T22 | Mehmet |
| T24 Head movement test | 7 Dec – 12 Dec | 1 | T18, T21 | Mehmet |
| T25 Java snippets and experience groups | 7 Dec – 15 Dec | 1 | T5, T11 | Sude |
| T26 Dataset conversion to STA input | 7 Dec – 21 Dec | 2 | T22, T25 | Burcu |
| T27 Trending paths and leave-one-out test | 13 Dec – 21 Dec | 1 | T13, T26 | Burcu |
| T28 Consent screen and code view | 14 Dec – 17 Dec | 0.5 | T22, T25 | İrem |
| T29 Webcam noise and video stream demo | 16 Dec – 19 Dec | 0.5 | T21, T27 | Mehmet |
| T30 Prototype acceptance check | 15 Dec – 27 Dec | 2 | T18, T28 | Burcu |
| T31 Result screen | 17 Dec – 24 Dec | 1 | T27 | İrem |
| T32 Dataset citation, licence and ethics note | 20 Dec – 22 Dec | 0.5 | T25 | Sude |
| T33 Baseline and statistical tests | 21 Dec – 22 Dec | 0.5 | T27 | Mehmet, Burcu |
| T34 Pilot protocol and demo rehearsal | 22 Dec – 28 Dec | 1 | T28, T31 | Sude, İrem |
| T35 Final report sections | 16 Dec – 27 Dec | 1.5 | M10 | All |
| T36 Report integration and submission | 22 Dec – 29 Dec | 1 | T35 | Mehmet |
| T37 End-to-end prototype and webcam code reading test | 23 Dec – 27 Dec | 0.5 | T19, T23, T28 | Mehmet |

Table: Tasks of the semester with dates, durations, dependencies and owners

The longest dependent chain runs through the dataset: T5 → T25 → T26 → T27 → T33. A delay in this chain delays the evaluation of the classifier. The webcam chain (T12 → T21 → T23) runs in parallel and does not wait for it.

## 5.2 Gantt Chart

![Gantt chart of the milestones and tasks of the semester](gantt.svg)
