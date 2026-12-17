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
| `docs/dec-XX-*.md` | Findings per task (Turkish): result, method, measurements, limitations |
| `docs/srs/`, `docs/sdd/` | Course report drafts (requirements, design) |
| `docs/toplantilar/` | Meeting notes (Turkish) |
| `tools/check.py` | Runs every check: lint, format, self-checks |
| `AGENTS.md` | Working rules for the team and its coding agents |

## Pipeline entry points

One row per step of "How it works". Every script prints its usage in its module docstring, and
`<script> --test` runs its self-check (also run by `tools/check.py`). Findings: `docs/dec-XX-*.md`.

| Step | Script | Needs |
|---|---|---|
| 2 Gaze, 3 Fixations, 4 Calibration | [`fixations.py`](experiments/dec-84/fixations.py) (gaze models: [`dec-45`](experiments/dec-45/README.md)) | model weights, a recording |
| 2–4 Accuracy on known points | [`analyze.py`](experiments/dec-39/analyze.py), [`accuracy.py`](experiments/dec-84/accuracy.py) | a `pilot.html` recording |
| 5 AOI grid | [`grid.py`](experiments/dec-64/grid.py), [`aoi_grid.py`](experiments/dec-83/aoi_grid.py) | code images |
| Fixations from the public dataset | [`extract_fixations.py`](experiments/dec-104/extract_fixations.py) | Peitek et al. (2022) data, `I2MC` |
| Fixations → STA input | [`convert.py`](experiments/dec-104/convert.py) | fixations CSV |
| 6 Trending path | [`run_sta.py`](experiments/dec-63/run_sta.py) | upstream STA-DS script |
| 6 Compare with trending paths | [`compare.py`](experiments/dec-68/compare.py) | two trending paths |
| 6 Leave-one-out accuracy | [`leave_one_out.py`](experiments/dec-102/leave_one_out.py) | converter output, upstream STA-DS script |
| Grid cell vs gaze error | [`cell_size.py`](experiments/dec-101/cell_size.py) | none |

**Synthetic chain.** [`fixations_synthetic.csv`](experiments/dec-67/fixations_synthetic.csv) →
`convert.py` → `run_sta.py` → `compare.py`; exact commands in
[`docs/dec-67-trending-path.md`](docs/dec-67-trending-path.md). The full chain needs the upstream STA-DS
script, which is not in this repository. Synthetic results show the code runs, not that the method works.

**Smoke test without STA-DS** (only the converter and the comparison, not the full pipeline):

```
python3 experiments/dec-104/convert.py experiments/dec-67/fixations_synthetic.csv --size "Code A=747x435" --out /tmp/dec-smoke
python3 experiments/dec-68/compare.py --table experiments/dec-68/synthetic_cases.csv --novice ABDEFGAHEGI --experienced AEHEDI
```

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
