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
| DEC-15 Proposal papers | 13 Oct – 20 Oct | 1 | M1 | All |
| DEC-38 Team setup, roles and meeting notes | 13 Oct – 22 Oct | 1.5 | M1, M2 | Mehmet |
| DEC-22 Video capture and gaze library research | 13 Oct – 20 Oct | 1 | M1 | Mehmet |
| DEC-44 Video platform choice | 21 Oct – 27 Oct | 1 | M2 | Burcu, Mehmet |
| DEC-33 Public dataset list | 23 Oct – 26 Oct | 0.5 | M2 | Sude |
| DEC-36 SRS related work and references | 23 Oct – 27 Oct | 1 | DEC-15 | Burcu |
| DEC-24 SRS requirements and functions | 23 Oct – 27 Oct | 1 | DEC-22, DEC-44 | All |
| DEC-20 SRS review and slides | 26 Oct – 27 Oct | 0.5 | DEC-36, DEC-24 | Mehmet, Sude |
| DEC-58 SRS presentation preparation | 4 Nov – 8 Nov | 1 | M4, DEC-33, DEC-36 | Mehmet, Sude, Burcu |
| DEC-61 SRS feedback fixes | 10 Nov – 26 Nov | 2.5 | M5 | Burcu, Mehmet |
| DEC-28 Literature surveys and dataset questions | 28 Oct – 26 Nov | 4 | DEC-15 | Sude, Burcu |
| DEC-39 Gaze model test (MediaPipe, L2CS-Net) | 18 Nov – 1 Dec | 2 | DEC-22 | İrem |
| DEC-41 MiroTalk setup and STA tool | 19 Nov – 26 Nov | 1 | M6, DEC-44 | Mehmet |
| DEC-72 SDD diagrams and sections | 23 Nov – 27 Nov | 0.5 | M6, DEC-24 | Mehmet, İrem, Sude |
| DEC-78 SDD schedule, glossary and references | 23 Nov – 27 Nov | 0.5 | M6, DEC-24 | Burcu, Mehmet |
| DEC-73 SDD merge and consistency check | 25 Nov – 27 Nov | 0.5 | DEC-72, DEC-78 | Mehmet |
| DEC-81 SDD slides | 27 Nov – 29 Nov | 0.5 | DEC-73 | All |
| DEC-69 Calibration page | 1 Dec – 9 Dec | 1 | M6 | İrem |
| DEC-82 Upload of the webcam recording | 3 Dec – 5 Dec | 0.5 | DEC-41 | Mehmet |
| DEC-114 Repository checks and coding rules | 3 Dec – 6 Dec | 0.5 | M9 | Mehmet |
| DEC-84 Fixations from webcam video | 4 Dec – 9 Dec | 1 | DEC-39, DEC-41 | Mehmet |
| DEC-64 3×3 AOI grid | 5 Dec – 15 Dec | 1.5 | M6 | Burcu |
| DEC-66 Webcam fixations to AOI sequence | 7 Dec – 10 Dec | 0.5 | DEC-84, DEC-64 | Mehmet |
| DEC-115 Head movement and gaze-nc tests | 7 Dec – 14 Dec | 1 | DEC-69, DEC-84 | Mehmet |
| DEC-87 Java snippets and experience groups | 7 Dec – 15 Dec | 1 | DEC-33, DEC-28 | Sude |
| DEC-104 Dataset conversion to STA input | 7 Dec – 21 Dec | 2 | DEC-64, DEC-87 | Burcu |
| DEC-67 Trending paths and leave-one-out test | 13 Dec – 21 Dec | 1 | DEC-41, DEC-104 | Burcu |
| DEC-90 Consent screen and code view | 14 Dec – 17 Dec | 0.5 | DEC-64, DEC-87 | İrem |
| DEC-103 Webcam noise and video stream demo | 16 Dec – 19 Dec | 0.5 | DEC-84, DEC-67 | Mehmet |
| DEC-89 Prototype acceptance check | 15 Dec – 27 Dec | 2 | DEC-69, DEC-90 | Burcu |
| DEC-85 PDF report | 17 Dec – 24 Dec | 1 | DEC-67 | İrem |
| DEC-107 Dataset citation, licence and ethics note | 20 Dec – 22 Dec | 0.5 | DEC-87 | Sude |
| DEC-108 Baseline and statistical tests | 21 Dec – 22 Dec | 0.5 | DEC-67 | Burcu, Mehmet |
| DEC-86 Pilot protocol and demo rehearsal | 22 Dec – 28 Dec | 1 | DEC-90, DEC-85 | Sude, İrem |
| DEC-92 Final report sections | 16 Dec – 27 Dec | 1.5 | M10 | All |
| DEC-91 Report integration and submission | 22 Dec – 29 Dec | 1 | DEC-92 | Mehmet |
| DEC-70 End-to-end prototype and webcam code reading test | 23 Dec – 27 Dec | 0.5 | DEC-82, DEC-66, DEC-90 | Mehmet |

Table: Tasks of the semester with dates, durations, dependencies and owners

The longest dependent chain runs through the dataset: DEC-33 → DEC-87 → DEC-104 → DEC-67 → DEC-108. A delay in this chain delays the evaluation of the classifier. The webcam chain (DEC-39 → DEC-84 → DEC-66) runs in parallel and does not wait for it.

## 5.2 Gantt Chart

![Gantt chart of the milestones and tasks of the semester](gantt.png)
