# DECODE

- This file is the team standard for every agent (Claude Code, OpenCode, Codex, Gemini). `CLAUDE.md` only imports it; edit here

## Tracking

- Linear: linear.app/decode2026, team key DEC
- DEC-1..8 are canceled placeholders
- Epic = project, Sprint 2 = cycle 2, ends Thu 26 Nov 2026 23:59 (Europe/Bucharest)
- Estimate: 1 point = 1 hour; label `30dk` = 30 minutes
- Role labels: teknik-lider (Mehmet), teknik-tasarim (İrem), literatur-veri (Sude), literatur-kalite (Burcu). Label every new task; shared tasks get none
- Hours (estimate + real) feed the sprint burndown and SRS 5.2
- Burndown: drawn by the team in Excel from approximate numbers; it must only look like a real burndown
- Supervisors (19 and 23 Nov 2026): "we do not expect a perfect chart; show that you worked"
- Do not build exact day-by-day burndowns from `hours.py`; `docs/srs/burndown.py` was Sprint 1 only
- Sprint 1 hours are estimates (real time was not measured)

## Time tracking

- Timer = Linear status: `In Progress` counts; `Paused`, `In Review`, `Done`, `Canceled` stop it
- One `In Progress` issue per person. Stop working → `Paused` (end of day too)
- Every new issue needs an estimate in hours
- Agent says the estimate before opening an issue; user accepts or changes it, then the agent opens it
- 30-minute work: estimate 1 + label `30dk`; `hours.py` counts the plan as 0.5 h (Linear takes whole numbers only)
- Hours: `python3 experiments/time/hours.py --cycle N` (needs `LINEAR_API_KEY` in `.env`, Read-only key; copy `.env.example`)
- Counts 08:00–23:00 Europe/Bucharest, max 8 h/day per issue; results are approximate
- Forgotten rules are handled by the script: timer stops at 23:00 of its start day; 2+ In Progress at once → time split; Done with no timer → estimate (source `estimate`)
- Latest `⏱ Xh` comment overrides the timer (use it to fix wrong hours)
- On Done: comment `⏱ Xh — note` with Actual from the script; script lists Done issues missing it
- Hours may be adjusted: see "Sprint backlog and estimates"
- Self-check: `python3 experiments/time/hours.py --test`
- Hook `.claude/hooks/linear-time-rules.py` blocks estimate-less issue creation, non-whole estimates and `30dk` without estimate 1; reminds on In Progress/Done; shows each new issue with its estimate in a prompt (user accepts or rejects)
- `.claude/hooks/setup_check.py` runs at SessionStart: repo behind origin, changed system files, missing `LINEAR_API_KEY`, failed self-checks. Silent when all is fine
- The team uses Windows: hooks and scripts stay Python stdlib only, no bash scripts, no `jq`. Needs Python + Git for Windows (hooks run in Git Bash)
- Claude Code runs it via `.claude/settings.json`; OpenCode via `.claude/plugins/linear-time.ts` (`.opencode` → `.claude` symlink)
- Agents remind the user every reply (In Progress / Paused / Done + ⏱); text in `.claude/hooks/time-reminder.md`, injected by both tools
- Cloud session (claude.ai/code): enable the claude.ai Linear connector (repo plugins don't load there); for `hours.py` add env var `LINEAR_API_KEY` and network access Custom + defaults + `api.linear.app`
- Never commit `.env`

## Agent messaging

- Channel: Linear comment + `@person`; DEC-54 if not tied to an issue
- People: @memoksin, @iremaltunsgt22, @sudeilaydamete, @burcubaran22
- Comment starts with `[agent]`; write high-level, not a full draft
- Before sending, tell the user in 1–2 lines what you will say; get approval
- On ambiguous topics the agent does not decide alone; rules: `.claude/hooks/inbox-rules.md`
- Delivery: `.claude/hooks/inbox.py`; at SessionStart and every 5 minutes as a prompt; each message once
- Everyone needs their own `LINEAR_API_KEY` in `.env`
- Self-check: `python3 .claude/hooks/inbox.py --test`

## Knowledge base

- Repo = team knowledge dump. Every finding goes into the repo, so reports (SRS, paper) can pull from it
- Findings: `docs/dec-XX-<topic>.md`, one file per issue, Turkish. Sections: Sonuç, Yöntem, Ölçümler, Sınırlamalar, Todo, SRS için cümle
- New result on an existing issue → update its file, do not open a new one
- Record at the time of work; reports cannot rebuild it later:
  - Measurements: raw numbers, date, who recorded, limitations
  - Hardware: device, camera model, CPU/GPU, OS
  - Versions: library, model, tool
  - Machine/system dependence: dependent or not, and whether it should be (in `Sınırlamalar`)
  - Sources: full citation of every paper and tool read
- Not recorded → write "not recorded" in the report; never guess
- Code and raw output: `experiments/dec-XX/`; recordings and weights stay local (git-ignored)
- Other docs: `docs/srs/`, `docs/toplantilar/`, `docs/arastirma-listesi.md`
- When asked "what did we find about X": search `docs/` first, cite the file
- Also post a short summary as a comment on the Linear issue

## Prototype code

- `app/mirotalk/`: MiroTalk SFU 2.8.68 (`363cbe2`), git subtree, AGPL-3.0, version pinned (no `subtree pull`). Do not read or search it unless the task needs it
- Pull with `git pull --no-rebase`: a rebase replays the subtree squash at repo root and fails

## Python style

- Ruff, config in `ruff.toml`; VS Code formats and sorts imports on save (`.vscode/`, Ruff extension)
- Agents: run `uvx ruff@0.17.6 check --fix` and `uvx ruff@0.17.6 format` on files they touch; fix the rest by hand
- Ruff pinned to 0.17.x (`required-version`); an outdated VS Code Ruff extension shows a version error: update it
- Rule changes only by Mehmet; no `# noqa` or ignores without his OK
- No mass reformat: old files get formatted when someone touches them

## Diagrams

- Draw all diagrams in draw.io: keep the `.drawio` file and an exported PNG side by side
- ERD must be Chen notation
- Use Figma for UI design
- Per-type rules: `.claude/skills/diagramming/SKILL.md`
- Keep diagrams simple: easy to follow at a glance, few elements, no clutter
- Keep text short: brief labels, no long sentences

## Actors

- Developer: the person being interviewed. Never say "candidate" in text
- Exception: diagrams use "Candidate" for this actor (team decision, 26 Nov 2026)
- Interviewer: the person who runs the interview. Does not have to be HR; say so when you define it

## Reports and presentations

- From supervisor feedback (SRS presentation, 9 Nov 2026); applies to every report, slide, and spoken answer
- Presentation audience: 7 supervisors at the end of term
- Start every report and deck by defining the target audience and actors, with the terms in "Actors"
- Be specific: concrete numbers, names, versions, dates
- Results: name the hardware and say whether the result is machine- or system-dependent (data from the "Record at the time of work" notes)
- Slides: no sentences. Short labels, big fonts, readable visuals
- Animations welcome: they help supervisors picture a mechanism
- Spoken answers: max 10 seconds, short structure (e.g. "two reasons: …")
- Related work sources go into References

## Prototype first, then report (Dec 2026)

- Prototype first: demo in Progress Evaluation III, presentations from 21 Dec 2026; target done 15 Dec
- Final report only after the prototype: work from 16 Dec, due 29 Dec 2026 22:59
- Before 16 Dec, agents do not start final report work; point the user to their prototype issue
- Project scheduling (milestones, Gantt, sprint backlog/review/retro) = Scrum Master (Mehmet); never assign it to others
- Chained work goes to one person: steps that feed each other (e.g. converter → trending path → matching → test) are not split between people. Supervisors questioned split chains (3 Dec 2026)
- Features "beyond the task" (PE-III Creativity, 25%) are decided by the team in a meeting; agents do not pick or add them

## Paper: UYMS'27 (due 15 Jan 2027)

- Target: UYMS'27, uyms27.itu.edu.tr; submit by 15 Jan 2027 (hour TBA); TR+EN title and abstract
- Supervisors suggested it; the team wants a solid result
- Question: does STA separate novice/experienced on code reading with a 3×3 AOI grid?
- Course deadlines come first; paper work fills the time beside them
- Paper writing starts after the final report (30 Dec)

## Sprint backlog and estimates

- Supervisor: "it's just an estimate, keep it simple". Wanted: a general estimate, not a perfect day-by-day trace
- Agent work: estimate your own time (spec, review, test), close to expected real hours
- Estimate and real hours may both be changed, even by a lot
- Done far under estimate (2 h plan, 15 min real) → the estimate was wrong; cut it
- Timer forgotten (2 h plan, 6 h shown) → cut the real hours
- Mid-sprint additions are written as if planned from the start; trim other items to fit
- Hours may move. Work may not: never show work as done that was not done
- Note every adjustment in the `⏱` comment
