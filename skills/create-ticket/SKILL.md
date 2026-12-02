---
name: "create-ticket"
description: "Use when the user types /create-ticket or asks to create Jira MART tickets: 2 QC tasks per source ticket, the 2 sprint Epics, a bug, or a plain task. Plans with scripts/jira_ops.py, sends a review table, applies only after explicit approval."
---

# /create-ticket (Jira MART via `jira_ops.py`)

Site `ossworks.atlassian.net`, project **MART**, board 2929. Everything through `scripts/jira_ops.py` (REST, token in `~/Projects/CLAUDE/jira_config.json`), run per **Running scripts** in `CLAUDE.md` / `GEMINI.md`. No Atlassian MCP or browser for creating. Follow the **Jira rules** there.

| Command | Plan command |
|---|---|
| `/create-ticket qc MART-1 MART-2 …` | `qc-tasks MART-1 MART-2` |
| `/create-ticket epic N` | `epics N` (`epics active` for the active sprint) |
| `/create-ticket bug <description>` | → skill `create-bug-report` |
| `/create-ticket task <summary>` | `create --type Task …` |

Unclear type → ask.

## Flow (all types)

1. **Plan** — `epics`, `qc-tasks`, `create` only plan: they check duplicates, print a review table and save `jira-out/plan_<…>.json`. Nothing is written to Jira.
2. **Review table** from `jira-out/latest.md` + the plan path. Action column: `Sẽ tạo` = will create · `❓ Đã có` = same summary exists · `LỖI` = check failed.
   - `LỖI` → not checked, never create; tell the user.
   - `❓ Đã có` → ask whether to create anyway (default no).
3. Ask "Duyệt để tạo, hoặc cho mình biết dòng nào cần sửa/bỏ." → **stop, end the turn.** Edits → re-plan, resend.
4. **Apply** only on explicit approval ("ok", "duyệt", "tạo đi"): `python3 scripts/jira_ops.py apply jira-out/plan_<…>.json`. It creates only `Sẽ tạo` rows and re-checks duplicates first. Interrupted → rerun the exact same command.
5. **Result table** from `jira-out/latest.md`: key + link, Verified ✅/❌. ❌ → name the wrong field; never fix by deleting/recreating.

## Per type

**qc** — per source ticket, two child work items (parent = source), description empty:
`[QC] <source title> - Create TCs` · `[QC] <source title> - Execute TCs`.
Assignee and QC field = the token user (__QC_NAME__). Sprint from the source; source has none → ask, then re-plan with `--sprint KEY=<id|none>` or `--default-sprint <id|none>` (ids from `sprints`).

**epic** — `General Bug Sprint <N>` and `Automate Testcases Sprint <N>`, Sprint = N, description empty; only missing ones are planned. No N → `sprints`, ask the user to pick the active or nearest future sprint.

**task** — `create --type Task --summary "<summary>" [--parent KEY] [--assignee me|none|<accountId>] [--qc me|none] [--sprint <id>|none] [--description-file F]`. Defaults: assignee me, QC none, no sprint; ask if different.

## Delete (irreversible)

Only when the user names the key: show key + summary + status (`read KEY`), ask "Xoá vĩnh viễn <KEY> – <summary>?", then `delete KEY --confirm KEY`. No bulk deletes.
