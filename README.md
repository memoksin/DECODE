# DECODE

Webcam eye tracking for remote technical interviews. DECODE estimates whether a developer reading code is a
novice or an experienced programmer, from a normal webcam recording of the interview.

Graduation project, CNG 491/492, METU. Target paper: UYMS'27.

**Actors.** *Developer*: the person being interviewed. *Interviewer*: the person who runs the interview (not
necessarily HR).

**[Demo guide and current source map](src/README.md)** · [Session analysis](src/analysis/analyze_session.py) · [Offline STA](src/sta/predict.py)

## How it works

1. **Record**: the interview runs in MiroTalk SFU; the Developer's webcam is recorded in the browser (WebM).
2. **Calibration**: one webcam frame for each of 9 on-screen targets personalizes the gaze-nc model.
3. **Gaze**: gaze-nc estimates the gaze point for every frame, converted to visual angles.
4. **Fixations**: the I-DT algorithm groups gaze samples into fixations (start, duration, position).
5. **Areas of interest**: each fixation is assigned to a cell of a 3×3 grid over the code.
6. **Scanpath Trend Analysis (STA)**: the Developer's AOI sequence is compared with the trending paths of novice
   and experienced programmers.

Analysis runs after the session, not live.

## Repository map

| Path | Contents |
|---|---|
| [`src/`](src/README.md) | DECODE screens, session controller, gaze analysis, report and reference paths |
| `app/mirotalk/` | MiroTalk SFU 2.8.68 (AGPL-3.0), vendored as a git subtree: the video call and recording |
| `experiments/dec-XX/` | Code and results of one task (`DEC-XX` = Linear issue). Each has its own README where needed |
| `docs/dec-XX-*.md` | Findings per task (Turkish): result, method, measurements, limitations |
| `docs/srs/`, `docs/sdd/` | Course report drafts (requirements, design) |
| `docs/toplantilar/` | Meeting notes (Turkish) |
| `tools/check.py` | Runs every check: lint, format, self-checks |
| `AGENTS.md` | Working rules for the team and its coding agents |

## Pipeline entry points

| Task | Start here |
|---|---|
| Follow one interview | [Web](src/web/decode.js) → [server](src/server/Decode.js) → [analysis](src/analysis/analyze_session.py) → [report](src/analysis/report.html) |
| Build reference paths | [Dataset](src/dataset/batch_fixations.py) → [converter](src/sta/convert.py) → [STA](src/sta/sta_tolerance.py) → [save paths](src/sta/predict.py) |
| Compare one sequence | [predict](src/sta/predict.py) → [Levenshtein and label](src/sta/compare.py) |
| Evaluate held-out readers | [Tolerance sweep](src/sta/tolerance_sweep.py) · [accuracy metrics](src/sta/sta_w4a.py) · [limitations](docs/dec-102-leave-one-out.md) |

**Smoke test on synthetic data** (converter and comparison only). Synthetic results show the code runs,
not that the method works.

```
python3 src/sta/convert.py experiments/dec-67/fixations_synthetic.csv --size "Code A=747x435" --out /tmp/dec-smoke
python3 src/sta/compare.py --table experiments/dec-68/synthetic_cases.csv --novice ABDEFGAHEGI --experienced AEHEDI
```

## Run the checks

Needs [uv](https://docs.astral.sh/uv/).

```
python tools/check.py
```

The same command runs in CI on every push.

## Run the gaze pipeline

See [local setup](src/README.md#local-setup). Keep recordings, weights and generated reports out of Git.

## Team

Mehmet (technical lead, Scrum Master), İrem (technical design), Sude (literature and data), Burcu (literature
and quality).

## Licence

`app/mirotalk/` is AGPL-3.0 (see its own licence file).
