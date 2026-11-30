---
name: "create-bug-report"
description: "Use after run-test finishes with FAILED TCs, or when the user types /create-bug-report, to write bug reports in the team template (title [ENV][Feature], Steps to Reproduce, Expected, Actual, screenshot)."
---

# Create bug report — a2zflow

Write a bug report for each **FAILED** TC using the template below, with a screenshot. Create Jira issues only after explicit user approval.

## 1. When to run

- **Automatically after `/run-test`**: run-test finished with ≥1 `FAILED` TC → run this skill for those TCs. `BLOCKED` TCs get no bug (environment/precondition issue, not a product defect).
- **Direct call**: `/create-bug-report [TC_ID...]` → use the latest run log (`tickets/<KEY>/runs/*/run-log.md`, `tickets/<KEY>/run-log_*.md`, or results in chat). No run log → ask the user to describe the defect.
- No FAILED TC → say "No bugs to create" and stop.

## 2. Template (keep the structure exactly, English)

**Title**

```text
[<ENV>][<Feature>] <Short issue summary>
```

- `<ENV>`: `DEV STAGE` for `dev.a2zflow.ai`; other environments use the tag the user gave for that run (e.g. `STAG`). Don't guess — ask if unclear.
- `<Feature>`: node/screen/feature name (e.g. `Gmail`, `Human in the Loop`, `Overview`), from the sheet tab, Scenario or MART ticket.
- Short summary describing the wrong behavior (e.g. `Incorrect error message when revoking account`), not all caps, no trailing period.

**Body**

```text
<1–2 sentences: context + user action + what the system does wrong>

Steps to Reproduce:

1. <step>
2. <step>
3. <step>


Expected Result: <correct result>

Actual Result: <observed result>
<screenshot>
```

Reference example:

```text
Title: [DEV STAGE][Gmail] Incorrect error message when revoking account

When a user revokes access to their connected Gmail account and attempts to test the Gmail node, the system displays a generic "Invalid credentials" error message in the Output tab

Steps to Reproduce:

1. Add a Gmail node to the workflow and successfully connect a Gmail account.
2. Revoke the application's access to the connected account (e.g., via Google Account security settings).
3. Return to the workflow and click Test on the Gmail node.
4. Navigate to the Output tab to view the error details.


Expected Result: The error message should be: Authentication failed. Please reconnect your Gmail account.

Actual Result: The system displays a misleading Invalid credentials error message
<image screen shot>
```

## 3. Content from the TC

| Part | Source | Rule |
|---|---|---|
| Description | Scenario + Actual Result | "When a user …, the system …". Don't speculate on the cause. |
| Steps to Reproduce | Pre-condition + Test Steps + Test Data | Numbered action sentences, each ending with a period. Pre-condition becomes the first step. Use the **exact data used** (workflow name `QA-AUTO-…`, input values) so devs can reproduce. Last step is where the defect shows. |
| Expected Result | Sheet's Expect Result | Quoted text kept word for word. Never adjust to actual behavior. |
| Actual Result | Actual Result written to the sheet / observed | Exact error text shown. No logs, no stack traces. |
| Screenshot | Taken when the TC FAILED | See §4. |

Never invent steps, data or results. Missing info → ask (unattended → write `[NEEDS CLARIFICATION]` in the gap and mention it in the summary).

## 4. Screenshot

- During run-test, when a TC FAILS, immediately capture the defect with Claude in Chrome `computer` action `zoom` on the area (panel/node/Output tab) with `save_to_disk: true`. **1 image per bug** showing what Actual Result describes; extra images only if truly needed.
- Not captured during the run → reproduce the steps and capture. Can't reproduce → state in the bug that no screenshot is available.
- Never expose passwords, tokens or unrelated personal emails in images.
- Save: `/mnt/user-data/outputs/<KEY>_bugs/<TC_ID>.png` → `SendUserFile` → `device_commit_files` to `__PROJECT_DIR__/tickets/<KEY>/bugs/<TC_ID>.png`. No MART key → use the sheet tab name for `<KEY>`.

## 5. Output files

- One file per bug: `tickets/<KEY>/bugs/<TC_ID>_bug.md` (title on line 1, body per template, screenshot line = image file name `<TC_ID>.png`), written on the user's Mac via `device_bash`.
- Send a review table in chat:

| # | TC ID | Title | Severity | Screenshot | File |
|---|---|---|---|---|---|

  plus each bug's content (per template) for the user to read.

## 6. Create on Jira (only after approval)

Per the Jira rules in CLAUDE.md:

1. Ask Sprint/Parent: suggest Epic `General Bug Sprint <N>` of the current sprint; user confirms. Assignee empty unless the user names one.
2. Plan (read-only, checks duplicate summaries):
   `cd $HOME/mnt/__PROJECT_NAME__ && python3 scripts/jira_ops.py create --type Bug --summary "<title>" --description-file tickets/<KEY>/bugs/<TC_ID>_bug.body.txt [--parent <EPIC>] [--sprint <ID>] [--qc me]`
   (`.body.txt` = body without the title line.) `device_bash` gets `403 from proxy` → give the user the Terminal command, wait for "xong", read `jira-out/latest.md`.
3. Send the review table from the plan → wait for explicit approval ("ok", "tạo đi") → `python3 scripts/jira_ops.py apply <plan>`.
4. `jira_ops.py` can't attach images: remind the user to drag `tickets/<KEY>/bugs/<TC_ID>.png` into the new issue (at `<screenshot>` in the description).
5. Once keyed: append `Bug: <KEY>` to the TC's Note in the sheet (run-test §6.3) and update the run log.

## 7. Finish

Summary table: TC ID · Title · Jira key + link (or "not created") · image attached or not · items waiting on the user.
Reply to the user in Vietnamese.
