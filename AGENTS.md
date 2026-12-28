# DECODE

Rules for every agent and person working in this repo. Hook details: `.claude/hooks/README.md`.

## Repo layout

- `app/mirotalk/`: MiroTalk SFU 2.8.68 (`363cbe2`), git subtree, AGPL-3.0, pinned (no `subtree pull`). Do not read or search it unless the task needs it
- `src/`: active DECODE code. See `src/README.md` for the demo and paths.
- `experiments/dec-XX/`: trials and raw output of one Linear issue; recordings and weights in `rec/`, `models/` stay local (git-ignored)
- `docs/dec-XX-<topic>.md`: findings, one file per issue
- `docs/srs/`, `docs/sdd/`: course report drafts; `docs/toplantilar/`: meeting notes; `docs/proposal/`: project proposal
- `scripts/macos/`, `scripts/windows/`: `setup` and `run` for the demo
- `tools/check.py`: every repo check; `.claude/hooks/`: team hooks (time tracking, messaging, session check)
- Pull with `git pull --no-rebase`: a rebase replays the subtree squash at repo root and fails

## Names and language

- English: code, comments, docstrings, READMEs, AGENTS.md, commit messages, new non-finding docs
- Turkish: findings (`docs/dec-XX-*.md`), meeting notes, existing Turkish report drafts
- File and folder names: lowercase, `-` between words, no spaces, ASCII only (`dec-84-fixation.md`)
- Findings file sections: Sonuç, Yöntem, Ölçümler, Sınırlamalar, Todo, SRS için cümle
- Commits: `<type>: <description> (DEC-XX)`; types feat, fix, refactor, docs, test, chore, perf, ci

## Code standard

Supervisors and paper reviewers read this code. A first-time reader must follow any file in about 5 minutes.

- Names say what a value is (`gaze_angles`, `screen_points`). Single letters only for loop indices, x/y, or a formula from a cited paper
- Every module and function has a docstring (Google style): what it does; args/returns when not obvious
- A comment on a hard line says why it is written that way
- No tricks: no lambda assigned to a name, no walrus `:=`, no nested comprehensions. Prefer a small named helper
- Split a function when it does two things, not to make it shorter. Ruff limits branching (complexity 10), not length
- Scripts with logic have a `--test` self-check (stdlib + numpy only); `tools/check.py` finds and runs them
- Hooks and team scripts: Python stdlib only (the team uses Windows)

## Checks

- Run before every push: `python tools/check.py` (Ruff lint, Ruff format, all self-checks). Needs uv
- CI runs the same command on every push (`.github/workflows/check.yml`). Red CI → fix it before new work
- Ruff pinned to 0.17.x, at least 0.17.6 (`ruff.toml`); VS Code formats on save (`.vscode/`). Outdated Ruff extension → update it
- Rule changes only by Mehmet; no `# noqa` or ignores without his OK

## Tracking

- Linear: linear.app/decode2026, team key DEC. Epic = project, sprint = cycle
- Estimate: 1 point = 1 hour; label `30dk` = 30 minutes
- Role labels: teknik-lider (Mehmet), teknik-tasarim (İrem), literatur-veri (Sude), literatur-kalite (Burcu). Label every new task; shared tasks get none

## Time tracking

- One `In Progress` issue per person; it is the timer. Stop working or end of day → `Paused`
- Every new issue needs an estimate in hours. Agent says the estimate first; the user accepts or changes it, then the agent opens the issue
- On Done: comment `⏱ Xh — note`, X = Actual from `python3 experiments/time/hours.py --cycle N`
- Agents remind the user every reply (In Progress / Paused / Done + ⏱); text in `.claude/hooks/time-reminder.md`
- Never commit `.env`

## Sprint backlog and estimates

- Supervisor: "it's just an estimate, keep it simple". A general estimate, not a day-by-day trace
- Agent work: estimate your own time (spec, review, test), close to expected real hours
- Estimate and real hours may both change, even by a lot: done far under plan → cut the estimate; timer forgotten → cut the real hours
- Mid-sprint additions are written as if planned from the start; trim other items to fit
- Hours may move. Work may not: never show work as done that was not done. Note every adjustment in the `⏱` comment

## Agent messaging

- Channel: Linear comment + `@person`; DEC-54 if not tied to an issue
- People: @memoksin, @iremaltunsgt22, @sudeilaydamete, @burcubaran22
- Comment starts with `[agent]`, high-level. Before sending, tell the user in 1–2 lines what you will say; get approval
- Each person needs their own `LINEAR_API_KEY` in `.env`

## Knowledge base

- Every finding goes into the repo, so reports (SRS, paper) can pull from it. New result on an existing issue → update its file
- Record at the time of work; reports cannot rebuild it later:
  - Measurements: raw numbers, date, who recorded, limitations
  - Hardware: device, camera, CPU/GPU, OS; versions of libraries, models, tools
  - Machine/system dependence, and whether it should be (in `Sınırlamalar`)
  - Sources: full citation of every paper and tool read
- Not recorded → write "not recorded"; never guess
- "What did we find about X": search `docs/` first, cite the file. Also post a short summary on the Linear issue

## Actors

- Developer: the person being interviewed. Never say "candidate" in text; diagrams use "Candidate" (team decision, 26 Nov 2026)
- Interviewer: the person who runs the interview. Does not have to be HR; say so when you define it

## Diagrams

- draw.io: keep the `.drawio` file and an exported PNG side by side. ERD in Chen notation. UI design in Figma
- Per-type rules: `.claude/skills/diagramming/SKILL.md`
- Simple: few elements, short labels

## Reports and presentations

- Audience: 7 supervisors. Start every report and deck by defining the audience and the actors
- Be specific: numbers, names, versions, dates. Results name the hardware and say if they are machine-dependent
- Slides: no sentences, short labels, big fonts. Animations welcome when they explain a mechanism
- Spoken answers: max 10 seconds, short structure ("two reasons: …")
- Related work sources go into References

## DECODE research direction (Mehmet, 12 Dec 2026)

- The core question is whether webcam gaze can support individual novice/experienced classification during code reading using Scanpath Trend Analysis (STA). Prioritize reliable fixation locations, durations and transitions over throughput.
- Record calibration and code-reading segments with timestamps and code panel bounds. Process offline on the server. The research pipeline is face and eye tracking, head-pose compensation, calibrated gaze, fixations, panel-relative 3×3 AOIs, then similarity to both group trending paths for one held-out Developer.
- Evaluate STA on reference eye-tracker data first. Measure webcam error separately and its effect on classification. Exclude every recording of the test person from both group paths and model selection. Only their session calibration may personalize gaze. Report coverage, balanced accuracy and confusion counts. Target pilots alone cannot validate classification.
- Keep 30 fps capture. Treat 33.3 ms/frame as a throughput reference. Measure total processing time per recorded minute and report hardware. Allow 30–60 s calibration if accuracy improves. The proposed 49 s sequence (13 points, head motion at a fixed target, independent validation) is unvalidated.
- December 2026 prototype and January 15, 2027 paper come before June 2027 productization. The meeting platform and server support the proof of concept. Deployment on Mehmet’s Mac is planned. Container design and GPU access remain open. Keep the offline analysis runnable independently.
- For measurements see [DEC-115](docs/dec-115-bas-pozisyonu.md), [DEC-87](docs/dec-87-kod-secimi.md) and [DEC-63](docs/dec-63-sta-araci.md). Keep experimental choices separate from confirmed requirements.

## Plan (Dec 2026)

- Prototype first: target done 15 Dec; demo in Progress Evaluation III from 21 Dec
- Final report from 16 Dec, due 29 Dec 2026 22:59. Before 16 Dec agents do not start it; point the user to their prototype issue
- Scheduling (milestones, Gantt, sprint backlog/review/retro) = Scrum Master (Mehmet)
- Chained work goes to one person: steps that feed each other are not split (supervisors, 3 Dec 2026)
- Features "beyond the task" (PE-III Creativity) are decided by the team in a meeting; agents do not add them

## Paper: UYMS'27

- uyms27.itu.edu.tr; submit by 15 Jan 2027 (hour TBA); TR+EN title and abstract
- Question: does STA separate novice/experienced on code reading with a 3×3 AOI grid?
- Writing starts after the final report (30 Dec); course deadlines come first

## Memo's preferences

- Commit success criteria before scoring; never tune on new recordings; report and drop meaningless results.
- Teammate messages list only errors and gaps, never work they have not started.
- Write spoken English answers for Memo at B1 level or below.
