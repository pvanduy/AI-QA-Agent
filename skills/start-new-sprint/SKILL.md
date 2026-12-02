---
name: "start-new-sprint"
description: "Use when the user says \"start new sprint\", \"sprint mới\", \"new sprint\", \"bắt đầu sprint\" or \"kickoff sprint\": in order create the 2 sprint Epics → create QC tasks → clean up old files → one summary report. Every step stops for review."
---

# Start new sprint

Jira MART, board 2929, via `scripts/jira_ops.py` (flow and rules of skill `create-ticket`). This skill defines **order and stop points**. Each step ends with a review table; wait for explicit approval before the next. Don't merge steps; never skip step 3.

## Step 1 — Sprint Epics

1. Sprint N: the number the user gives; otherwise `python3 scripts/jira_ops.py sprints` and ask: active or nearest future sprint.
2. `python3 scripts/jira_ops.py epics <N>` → plans `General Bug Sprint <N>` and `Automate Testcases Sprint <N>` (Sprint = N, description empty) and marks existing ones.
3. Both exist → report keys + links, no approval needed. Otherwise review table → approval → `apply` → result table.

## Step 2 — QC tasks

1. Ask for the sprint's ticket IDs / links. **Remember this list** — step 3 reuses it. No IDs yet → stop after step 1 and remind the user (step 3 waits too).
2. `python3 scripts/jira_ops.py qc-tasks <KEY...>` → per source: `[QC] <title> - Create TCs`, `[QC] <title> - Execute TCs` (child of source; assignee + QC = __QC_NAME__; sprint from source, ask if none).
3. Review table → approval → `apply` → verified result table.

## Step 3 — Clean up files (skill `sprint-cleanup`) — always runs

Keep list = step-2 source tickets + any in-progress ticket the user names. `plan` → review table (deletion is permanent) → approval → `apply --confirm` → result table. User says "không dọn" / "bỏ qua" → record "Skipped at user's request".

## End — one summary table

| Group | Content |
|---|---|
| Epics | created / existing (key + link) |
| QC tasks | created / existing (key + link) |
| Cleanup | items deleted + size, or skipped / error |
| Waiting on user | anything unfinished |

Unattended (scheduled) session → only send review tables; never create or delete.
