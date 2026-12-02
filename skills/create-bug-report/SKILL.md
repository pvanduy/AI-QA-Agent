---
name: "create-bug-report"
description: "Use after /run-test finishes with FAILED TCs, when the user types /create-bug-report or /create-ticket bug, or says \"log bug\" / \"tạo bug\": draft bugs in the team template ([ENV][Feature] title, Steps to Reproduce, Expected, Actual, screenshot), review, create in Jira MART via jira_ops.py only after approval."
---

# Create bug report (a2zflow → Jira MART)

Draft each bug in the team template, get approval, then create it with `scripts/jira_ops.py` (per **Running scripts** and **Jira rules** in `CLAUDE.md` / `GEMINI.md`).

## 1. Sources

- **After `/run-test`** with ≥1 FAILED TC → one bug per FAILED TC. BLOCKED never gets a bug (environment, not product).
- **`/create-bug-report [TC_ID...]`** → latest run: `tickets/<KEY>/runs/*/run-log.md` / `bug-drafts.md` / `evidence/`, or results in chat.
- **`/create-ticket bug <description>`** / "log bug" → the user's description; related ticket via skill `read-jira`.
- No FAILED TC → "No bugs to create", stop. Missing steps/actual/expected → ask; never invent (unattended → `[NEEDS CLARIFICATION]` in the gap).

## 2. Template (English, keep the structure exactly)

```text
Title: [<ENV>][<Feature>] <Short issue summary>

<1–2 sentences: context + user action + what the system does wrong>

Steps to Reproduce:
1. <step>
2. <step>

Expected Result: <correct result>
Actual Result: <observed result>
<screenshot>
```

- `<ENV>`: `DEV STAGE` for `dev.a2zflow.ai`; otherwise the tag the user gave for that run (`STAG`…). Unclear → ask.
- `<Feature>`: node/screen (e.g. `Gmail`, `Human in the Loop`) from the sheet tab, Scenario or ticket. Summary: the wrong behavior, sentence case, no trailing period.

Example:
```text
Title: [DEV STAGE][Gmail] Incorrect error message when revoking account
When a user revokes access to their connected Gmail account and tests the Gmail node, the Output tab shows a generic "Invalid credentials" error.
Steps to Reproduce:
1. Add a Gmail node to the workflow and connect a Gmail account.
2. Revoke the application's access in Google Account security settings.
3. Return to the workflow and click Test on the Gmail node.
4. Open the Output tab.
Expected Result: The error message should be: Authentication failed. Please reconnect your Gmail account.
Actual Result: The system displays a misleading Invalid credentials error message
<image screen shot>
```

| Part | From | Rule |
|---|---|---|
| Description | Scenario + Actual Result | "When a user …, the system …". No speculation on cause. |
| Steps | Pre-condition + Test Steps + Test Data | Pre-condition = step 1. Use the **exact data used** (workflow `QA-AUTO-…`, inputs) — the guideline requires reproducible data. Last step = where the defect shows. |
| Expected | Sheet's Expect Result | Word for word, quoted text kept. Never adjusted to actual behavior. |
| Actual | Actual Result / observed | Exact on-screen text. No logs or stack traces. |

## 3. Screenshot

One image per bug showing what Actual Result describes (taken during run-test; else reproduce and capture with Chrome `computer` → `zoom`, `save_to_disk: true`; can't reproduce → say no screenshot). Never show passwords, tokens or unrelated emails.
Save as `tickets/<KEY>/bugs/<TC_ID>.png` in the project (Cowork: `/mnt/user-data/outputs/…` → `SendUserFile` → `device_commit_files`). No MART key → sheet tab name as `<KEY>`.

## 4. Drafts and review

- One file per bug: `tickets/<KEY>/bugs/<TC_ID>_bug.md` (title line 1) and `<TC_ID>_bug.body.txt` (body only, for Jira).
- Several bugs → same-root-cause TCs may be merged into one bug (list TC IDs) — ask first.
- Review table in chat: `# | TC ID | Title | Severity→Priority | Screenshot | File`, plus each bug's full text.

## 5. Create in Jira (only after approval)

1. Fields: **Parent** = Epic `General Bug Sprint <N>` of the current sprint (`search 'project = MART AND issuetype = Epic AND summary ~ "\"General Bug Sprint\""'`); **Sprint** = current (`sprints`); **Priority** from severity (Critical→Highest, High, Medium, Low; none → ask); **Assignee** = developer the user names, else none; **QC** = me. Confirm with the user.
2. Plan: `python3 scripts/jira_ops.py create --type Bug --summary "<title>" --description-file tickets/<KEY>/bugs/<TC_ID>_bug.body.txt --parent <EPIC> --sprint <ID> --priority <P> --assignee <accountId|none> --qc me`
3. Review table from the plan → explicit approval → `apply <plan>` (skill `create-ticket` flow, steps 2–5).
4. `jira_ops.py` can't attach files: remind the user to drag `tickets/<KEY>/bugs/<TC_ID>.png` into the issue at `<screenshot>`.
5. Bug from a TC → append `Bug: <KEY>` to the TC's Note (run-test §6) and the run log.

## 6. Finish

Table: TC ID · Title · Jira key + link (or "not created") · screenshot attached? · items waiting on the user.
