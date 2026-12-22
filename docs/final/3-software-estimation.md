# 3 Software Estimation

We estimated the size of DECODE in Function Points and converted it to effort with Basic COCOMO (Boehm, 1981) and Jones's first-order estimation (METU NCC, 2026). We then checked the size with a second method, analogy with measured open-source code. The SRS used analogy only. We added Function Points because they measure the functions in Section 2 and do not depend on our choice of similar projects.

Part of DECODE is ready code. MiroTalk SFU provides the video room, the recording and the upload, and the original STA code builds the trending paths. We therefore show two scenarios: ready code counted and not counted.

## 3.1 Function Points

| **Type** | **Items** | **UTFP** |
|---|---|---|
| ILF | Interviewer, Session, Developer, Code stimulus + AOIs, Scanpath + result, Dataset, Trending path | 49 |
| EIF | Public dataset files, MiroTalk room | 10 |
| EI | Create/end session, Consent, Calibration, Upload + analyse, Import dataset, Build trending paths, Add code stimulus | 29 |
| EO | Classification report, Live status, Calibration feedback, Camera check, Model evaluation | 25 |
| EQ | Session list, Developers joined, Code view, Stimulus list | 12 |
| **Total** | | **125** |

Table: Unadjusted Function Points (UTFP) by type

ILF = internal logical file, EIF = external interface file, EI = external input, EO = external output, EQ = external inquiry.

- Value adjustment factor: VAF = 0.65 + 0.01 × 41 = 1.06, where 41 is the sum of the 14 general system characteristics.
- Ready code counted: adjusted Function Points (ATFP) = 125 × 1.06 = 132.5.
- Ready code not counted: ATFP = 97 × 1.06 = 102.8. This leaves out 28 UTFP: MiroTalk room, upload + analyse, live status, camera check, dataset import and trending paths.

## 3.2 Code size

| **Language** | **Share of code** | **LOC per FP** | **Source** |
|---|---|---|---|
| JavaScript | 34% | 47 | QSM (n.d.) |
| Python | 66% | 53.33 | Jones (2017), Table 16 |
| **Weighted** | | **51.18** | |

Table: Lines of code per Function Point

The language shares come from the analogy in Section 3.4. The QSM table has no Python value. Jones gives Python the same value as Java, so the Python size may be an upper bound.

| **Scenario** | **ATFP** | **Size** |
|---|---|---|
| Ready code counted | 132.5 | 6.78 KDSI |
| Ready code not counted | 102.8 | 5.26 KDSI |

Table: Code size in thousands of delivered source instructions (KDSI)

## 3.3 Effort and schedule

- **Basic COCOMO, organic mode:** MM = 2.4 × KDSI^1.05^ and TDEV = 2.5 × MM^0.38^. DECODE is organic: a small team, a familiar environment and no hard real-time constraints.
- **Jones's first-order estimation:** schedule = ATFP^j^ months and effort = ATFP^3j^ / 27 person-months. We use the exponents of the Business class: best j = 0.41, average 0.43, worst 0.46.

| **Method** | **Ready code counted** | **Ready code not counted** |
|---|---|---|
| Basic COCOMO | 17.9 PM, 2,722 h, 7.5 months | 13.7 PM, 2,086 h, 6.8 months |
| Jones, best | 15.1 PM, 2,295 h, 7.4 months | 11.1 PM, 1,680 h, 6.7 months |
| Jones, average | 20.2 PM, 3,077 h, 8.2 months | 14.6 PM, 2,219 h, 7.3 months |
| Jones, worst | 31.4 PM, 4,777 h, 9.5 months | 22.1 PM, 3,366 h, 8.4 months |

Table: Effort and schedule from Function Points (152 h per person-month)

## 3.4 Second method: analogy

For each module, we found open-source code that does the same job and counted its lines with "cloc".

| **Module** | **Language** | **SLOC** | **Measured analog** |
|---|---|---|---|
| Calibration page | JavaScript | 261 | WebGazer calibration demo (Papoutsaki et al., n.d.) |
| Consent and result pages | JavaScript | 206 | WebGazer heatmap page (103) × 2 (Papoutsaki et al., n.d.) |
| Code view with AOI grid | JavaScript | 150 | No analog found; team estimate |
| Backend: upload → Python job → report | JavaScript | 206 | MiroTalk Server.js recording endpoints (Pejic, n.d.) |
| Gaze pipeline | Python | 484 | Our gaze test code (170) + WebGazer ridge regression (314) (Papoutsaki et al., n.d.) |
| Fixations and AOI mapping | Python | 237 | EMIP-Toolkit AOI mapping and I-DT (Al Madi et al., n.d.) |
| STA and classification | Python | 366 | STA implementation with tolerance level (Eraslan, n.d.) |
| Dataset import | Python | 225 | EMIP-Toolkit dataset parsers (Al Madi et al., n.d.) |
| Model evaluation | Python | 290 | Eye-tracking classifier evaluation script (Gittingthehubbing, n.d.) |
| **Total new code** | | **2,425** | |

Table: Size of new code by module

The MiroTalk recording and upload code that we adapt is 826 SLOC (Pejic, n.d.).

| **Scenario** | **Size** | **Basic COCOMO** |
|---|---|---|
| MiroTalk code counted | 3,251 SLOC | 8.3 PM, 1,258 h, 5.6 months |
| MiroTalk code not counted | 2,425 SLOC | 6.1 PM, 925 h, 5.0 months |

Table: Effort and schedule from the analogy

## 3.5 Comparison with team capacity

The team capacity is 4 students × 28 weeks × 8.5 h/week = 952 h (6.3 PM). The rate of 8.5 h/week comes from the Sprint 1 plan: 102 h of tasks for 4 people over 3 weeks.

| **Estimate** | **Hours** | **× capacity** |
|---|---|---|
| Function Points + Basic COCOMO, ready code counted | 2,722 | 2.9 |
| Function Points + Basic COCOMO, ready code not counted | 2,086 | 2.2 |
| Function Points + Jones average, ready code counted | 3,077 | 3.2 |
| Function Points + Jones average, ready code not counted | 2,219 | 2.3 |
| Analogy, MiroTalk counted | 1,258 | 1.3 |
| Analogy, MiroTalk not counted | 925 | 1.0 |

Table: Estimates compared with the team capacity of 952 h

- The Function Point estimates are 2 to 3 times the capacity. Function Points count what the system does, so they also count work that ready code already does for us.
- The analogy counts only the code that we write, so it is close to the capacity.
- To stay within the capacity, we build the core path (F1–F6) first, reuse existing code (MiroTalk recording, EMIP-Toolkit parsers, the original STA code) and keep the research function (F9) as scripts.

The Function Points were counted by one team member, so the count was not checked by a second person.
