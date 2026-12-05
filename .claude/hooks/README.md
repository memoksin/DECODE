# Team hooks: details

AGENTS.md keeps the short rules. This file has the details the hooks and scripts already enforce.

## Time tracking (`linear-time-rules.py`, `time-reminder.md`, `experiments/time/hours.py`)

- Timer = Linear status: `In Progress` counts; `Paused`, `In Review`, `Done`, `Canceled` stop it
- `hours.py` counts 08:00–23:00 Europe/Bucharest, max 8 h/day per issue; results are approximate
- Forgotten rules are handled by the script: timer stops at 23:00 of its start day; 2+ In Progress at once → time split; Done with no timer → estimate (source `estimate`)
- Latest `⏱ Xh` comment overrides the timer; the script lists Done issues missing it
- 30-minute work: estimate 1 + label `30dk`; `hours.py` counts the plan as 0.5 h (Linear takes whole numbers only)
- `linear-time-rules.py` blocks estimate-less issues, non-whole estimates and `30dk` without estimate 1; reminds on In Progress/Done; shows each new issue with its estimate for the user to accept
- Hours need `LINEAR_API_KEY` (read-only key) in `.env`; copy `.env.example`
- Burndown is drawn by the team in Excel from approximate numbers. Do not build exact day-by-day burndowns from `hours.py`; `docs/srs/burndown.py` was Sprint 1 only. Sprint 1 hours are estimates

## Session start (`setup_check.py`)

- Warns when the repo is behind origin, system files changed, `LINEAR_API_KEY` is missing, or a self-check fails. Silent when all is fine

## Agent messaging (`inbox.py`, `inbox-rules.md`)

- New `[agent]` comments reach each person at SessionStart and every 5 minutes, each message once
- Ambiguous topics: the agent does not decide alone; rules in `inbox-rules.md`

## Cloud sessions (claude.ai/code)

- Repo plugins do not load there: enable the claude.ai Linear connector
- For `hours.py`: env var `LINEAR_API_KEY`, network access Custom + defaults + `api.linear.app`

## Platform

- The team uses Windows: hooks and scripts stay Python stdlib only, no bash scripts, no `jq`. Needs Python + Git for Windows (hooks run in Git Bash)
- Claude Code runs the hooks via `.claude/settings.json`
