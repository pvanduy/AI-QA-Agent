# GEMINI.md — Antigravity (agy) rules for `__PROJECT_NAME__`

**Read `CLAUDE.md` in this folder first and follow it** — its Commands, Running scripts, Jira rules and Conventions apply to you too (skip "Claude only" sections). Reply to the user in Vietnamese; work output in English.

agy specifics:
- Skills are in `.agents/skills/` (installed by `install.sh`, same content as the Claude skills — don't edit them here; edit the repo's `skills/` instead).
- Run scripts directly in this folder (`python3 scripts/...`); `device_bash`, `SendUserFile`, `device_*` and `Agent` subagent steps are Claude-only — skip them or use the plain local equivalent.
- When Claude delegates a test run to you (brief in `tickets/*/runs/*/batch-NN/brief.json`), follow the brief exactly: use only the tools it allows, write only inside `tickets/*/runs/`, never touch Jira.
