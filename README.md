# DECODE

Webcam eye tracking for remote technical interviews. DECODE estimates whether a developer reading code is a
novice or an experienced programmer, from a normal webcam recording of the interview.

Graduation project, CNG 491/492, METU. Target paper: UYMS'27.

**Actors.** *Developer*: the person being interviewed. *Interviewer*: the person who runs the interview (not
necessarily HR).

## How it works

1. **Record**: the interview runs in MiroTalk SFU; the Developer's webcam is recorded in the browser (WebM).
2. **Gaze**: L2CS-Net estimates gaze angles (yaw, pitch) for every frame.
3. **Fixations**: the I-DT algorithm groups gaze samples into fixations (start, duration, position).
4. **Calibration**: a 9-point calibration maps gaze angles to screen positions, as a percent of the screen.
5. **Areas of interest**: each fixation is assigned to a cell of a 3×3 grid over the code.
6. **Scanpath Trend Analysis (STA)**: the Developer's AOI sequence is compared with the trending paths of novice
   and experienced programmers.

Analysis runs after the session, not live.

## Repository map

| Path | Contents |
|---|---|
| `app/mirotalk/` | MiroTalk SFU 2.8.68 (AGPL-3.0), vendored as a git subtree: the video call and recording |
| `experiments/dec-XX/` | Code and results of one task (`DEC-XX` = Linear issue). Each has its own README where needed |
| `experiments/dec-39/` | Gaze pilot: MediaPipe vs L2CS-Net on known screen points |
| `experiments/dec-84/` | Recording → gaze → fixations; accuracy on known points |
| `experiments/dec-63/` | STA tool run on sample input |
| `docs/dec-XX-*.md` | Findings per task (Turkish): result, method, measurements, limitations |
| `docs/srs/`, `docs/sdd/` | Course report drafts (requirements, design) |
| `docs/toplantilar/` | Meeting notes (Turkish) |
| `tools/check.py` | Runs every check: lint, format, self-checks |
| `AGENTS.md` | Working rules for the team and its coding agents |

## Run the checks

Needs [uv](https://docs.astral.sh/uv/).

```
python tools/check.py
```

The same command runs in CI on every push.

## Run the gaze pipeline

The models and their weights are set up once, as in `experiments/dec-45/README.md`. Then:

```
cd experiments/dec-84
uv run --project ../dec-45 --python 3.12 python fixations.py rec/session.webm
```

Recordings and model weights are not in the repository (privacy and size).

## Team

Mehmet (technical lead, Scrum Master), İrem (technical design), Sude (literature and data), Burcu (literature
and quality).

## Licence

`app/mirotalk/` is AGPL-3.0 (see its own licence file).
