---
name: "sprint-cleanup"
description: "Use at start new sprint (step 3, after Epics and QC tasks) or when the user wants to clean up/delete unneeded files in __PROJECT_NAME__ (\"dọn file\"): old tickets, jira-out logs, .DS_Store."
---

# Clean up files after start new sprint

Project: `__PROJECT_DIR__` (in `device_bash`: `$HOME/mnt/__PROJECT_NAME__`).
Script: `scripts/sprint_cleanup.py` (stdlib; commands `plan` and `apply --confirm`).

## What gets deleted / kept

| Deleted | Rule |
|---|---|
| `tickets/<KEY>/` | KEY **not** in the new sprint's ticket list → whole folder (CSV, run logs, evidence) |
| `jira-out/*` | Everything except `latest.md` (check/read/search logs, plan_*.json) |
| `.DS_Store` | Everywhere |

Never touched: `scripts/ skills/ guidelines/ templates/ setup/ 00-index/ claude/ CLAUDE.md jira_config.json`.
Deletion is **permanent** (no Trash). Test cases remain on Google Sheets (link in `sheet-link.md`).

## Flow

1. **Keep list** = source tickets of the new sprint (pasted in step 2 of "start new sprint"). Missing → ask the user for IDs; or read from Jira with `python3 scripts/jira_ops.py search "project = MART AND sprint = <id>"`. No list → don't run (it would delete all of tickets/).
2. **Plan (no deletion):**
   ```
   cd $HOME/mnt/__PROJECT_NAME__ && python3 scripts/sprint_cleanup.py plan --keep MART-xxxx MART-yyyy --sprint N
   ```
3. **Send the review table** exactly as printed (item, reason, file count, size, modified date). Add one line: deletion is permanent; name any extra tickets to keep and `plan` will be rerun with more `--keep`.
4. **Wait for explicit approval** ("ok", "xoá đi", "duyệt"). No approval / silence → don't delete.
5. **Delete:**
   - First time in the session, `device_bash` has no delete permission → call `device_request_delete_permission` for `__PROJECT_DIR__`, reason states the item count.
   - Then `python3 scripts/sprint_cleanup.py apply --confirm` (deletes only the items in the just-reviewed `.sprint-cleanup-plan.json`).
   - Permission denied → give the user the Terminal command `cd __PROJECT_DIR__ && python3 scripts/sprint_cleanup.py apply --confirm`, wait for "xong".
6. **Send the result table** printed by the script. Error rows → tell the user; rerunning `apply --confirm` is safe.

## Notes

- Don't add deletion rules beyond the table; other file types → ask the user, change the script, never delete by hand.
- Don't delete an in-progress ticket folder the user mentions even if not in the new sprint — add it to `--keep`.
- Inside "start new sprint": include cleanup results in the final summary table.
- Reply to the user in Vietnamese.
