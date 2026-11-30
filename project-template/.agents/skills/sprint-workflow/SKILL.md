---
name: sprint-workflow
description: Use when user says "start new sprint", "sprint mới", "new sprint", "bắt đầu sprint", or "kickoff sprint". Guides a 3-step sprint kickoff: create Epics, create QC tasks, and cleanup old files.
---

# Sprint Workflow: New Sprint Kickoff

Triggered when user says "start new sprint" (or "sprint mới", "new sprint", "bắt đầu sprint", "kickoff sprint").
Run the 3 steps below in order. Each step ends with a review table — wait for user approval before moving to the next step.

## Step 1 — Sprint Epics
1. Determine sprint N: use the number if user provides it. If not → ask user to choose between the active sprint and the nearest future sprint (read from board 2929: `python3 scripts/jira_ops.py sprints`).
2. Check if the 2 Epics already exist (`python3 scripts/jira_ops.py epics <N>`), then only create the missing ones:
   - `General Bug Sprint <N>`
   - `Automate Testcases Sprint <N>`
3. Set Epic's Sprint field = sprint N, leave description empty.
4. Send review table (include existence check column) → user approves → create → result table.

## Step 2 — Create QC Tasks
1. Ask user to paste the list of ticket IDs (or Jira links) for the sprint. If no IDs yet → stop after Step 1 and remind user to paste IDs when ready.
2. For each parent ticket, create 2 child work items (parent = original ticket) using:
   `python3 scripts/jira_ops.py qc-tasks KEY1 KEY2 ...`
   - `[QC] <original ticket title> - Create TCs`
   - `[QC] <original ticket title> - Execute TCs`
3. Assignee and QC field = __QC_NAME__ (Jira account in `jira_config.json`); Sprint follows the parent ticket (if parent has no sprint → ask user); leave description empty.
4. Review table → user approves → create → verify.

## Step 3 — Sprint Cleanup (old files)
1. After Step 2 (ticket list available), run:
   `python3 scripts/sprint_cleanup.py plan --keep <new sprint KEYs> --sprint <N>` (list only, no deletion).
2. Send review table (items to delete, reason, file count, size). Warn: deletion is **permanent**.
3. User explicitly approves ("ok", "delete it") → `python3 scripts/sprint_cleanup.py apply --confirm` → result table. No approval = no deletion.
4. If Step 2 was skipped (no ticket IDs) → ask user for the list of keys to keep; if unavailable → skip Step 3.

## End of Workflow
Send a summary report table: Epics and tasks created (key + link), already existed (skipped), errors, files cleaned, and items still pending user action.
