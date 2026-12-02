---
name: "sprint-cleanup"
description: "Use at start new sprint (step 3) or when the user wants to clean up / delete unneeded files in the QA project (\"dọn file\"): old ticket folders, jira-out logs, .DS_Store. Plan → review → delete only after approval."
---

# Clean up project files

Script: `scripts/sprint_cleanup.py` (stdlib; `plan`, then `apply --confirm`), run per **Running scripts** in `CLAUDE.md` / `GEMINI.md`.

| Deleted | Rule |
|---|---|
| `tickets/<KEY>/` | KEY **not** in the keep list → whole folder (CSV, runs, evidence) |
| `jira-out/*` | everything except `latest.md` |
| `.DS_Store` | everywhere |

Never touched: `scripts/ guidelines/ templates/ setup/ 00-index/ .agents/ CLAUDE.md GEMINI.md`. Deletion is **permanent** (no Trash); test cases stay in Google Sheets (`sheet-link.md`).

## Flow

1. **Keep list** = the new sprint's source tickets (from start-new-sprint step 2), plus any in-progress ticket the user mentions. Missing → ask, or `python3 scripts/jira_ops.py search "project = MART AND sprint = <id>"`. **No list → don't run** (it would delete all of `tickets/`).
2. **Plan:** `python3 scripts/sprint_cleanup.py plan --keep MART-xxxx MART-yyyy --sprint N` (deletes nothing).
3. Send the review table exactly as printed + "deletion is permanent; name extra tickets to keep". **Stop.**
4. Explicit approval ("ok", "xoá đi", "duyệt") → `python3 scripts/sprint_cleanup.py apply --confirm` (deletes only the reviewed `.sprint-cleanup-plan.json`). Cowork: call `device_request_delete_permission` first if needed; denied → give the user the Terminal command.
5. Send the result table. Error rows → tell the user; rerunning `apply --confirm` is safe.

Don't add deletion rules or delete by hand — other file types → ask, change the script.
