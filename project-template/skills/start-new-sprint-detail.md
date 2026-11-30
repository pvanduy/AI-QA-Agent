# Start new sprint — details

Split from `CLAUDE.md`. Read when the user says "start new sprint" / "sprint mới" / "new sprint" / "bắt đầu sprint" / "kickoff sprint".

Run the 3 skills below in order. Each step ends with a table for user review; wait for approval before the next.

### Step 1 — Skill `sprint-epics-via-antigravity`

1. Sprint N: use the number the user gives. Otherwise ask them to pick the active sprint or the nearest future sprint (sprint list from board 2929).
2. Check whether the 2 Epics exist, create only the missing ones:
   - `General Bug Sprint <N>`
   - `Automate Testcases Sprint <N>`
3. Epic Sprint field = sprint N, description empty.
4. Follow the skill: review table (with existence-check column) → approval → create → result table.

### Step 2 — Skill `jira-via-antigravity` (QC tasks)

1. Ask the user to paste the sprint's ticket IDs (or Jira links). No IDs yet → stop after step 1 and remind them to paste IDs when ready.
2. Per source ticket, 2 **child work items** (parent = source):
   - `[QC] <source title> - Create TCs`
   - `[QC] <source title> - Execute TCs`
3. Assignee and QC field = __QC_NAME__ (Jira account in `jira_config.json`); Sprint from source (source has none → ask); description empty.
4. Follow the skill: review table → approval → create → verify.

### Step 3 — Skill `sprint-cleanup` (remove unneeded files)

1. After step 2 (new sprint ticket list known): `python3 scripts/sprint_cleanup.py plan --keep <new sprint KEYs> --sprint <N>` — lists only, deletes nothing.
2. Send the review table (items, reason, file count, size). Note: deletion is **permanent**.
3. Explicit approval ("ok", "xoá đi") → `python3 scripts/sprint_cleanup.py apply --confirm` → result table. No approval → no deletion.
4. Step 2 skipped (no ticket IDs) → ask for the tickets to keep; none → skip step 3.

### End

Send **one summary table**: Epics and tasks created (key + link), existing (skipped), errors, files cleaned, and items waiting on the user.
