# A2Z — QA Context Index

QA project for a2zflow: **review requirement → define TCs → execute TCs → verify bugs → bug reports**.
Structure updated: 2026-11-30.

## Structure

```
CLAUDE.md                            ← rules for Claude (read first)
GEMINI.md                            ← rules for Antigravity (agy)
00-index/README.md                   ← this file (index + conventions)
guidelines/                          ← team standards, rarely change
  QA_QC-Working-Guideline.md
  testcase-generation-prompt.txt
skills/                              ← reference docs for Claude skills
  execute-tcs-ref/                   ← sheet-io.md, reporting.md, a2zflow-notes.md (used by run-test)
  start-new-sprint-detail.md         ← details of the 3 "start new sprint" steps
  delegate-tcs-antigravity.md        ← v2 flow: Claude orchestrates, agy runs TCs
.agents/skills/                      ← skills for agy
templates/                           ← agy brief/schema, sheet-writeback.csv, run-log.md
setup/antigravity-setup.md           ← agy setup
scripts/
  jira_reader.py                     ← read tickets (description, AC, comments, attachments)
  jira_ops.py                        ← Jira ops: sprint epics, QC tasks, bug/task, read/delete
  validate_testcases_csv.py          ← validate test case CSV before Sheets import
  sprint_cleanup.py                  ← clean old files at start new sprint (plan → apply --confirm)
jira/<KEY>.md                        ← jira_reader.py output
jira-out/                            ← jira_ops.py output (latest.md, plan_*.json)
tickets/<KEY>/                       ← per-ticket output
  testcases_<YYYY-MM-DD>.csv  sheet-link.md
  runs/<YYYY-MM-DD>_<scope>/          ← one per TC run
    plan.md  sheet-writeback.csv  writeback-verify.json  run-log.md  bug-drafts.md
    batch-NN/  brief.json  status.json  results.json  review.json  evidence/
  bugs/<TC_ID>.png                   ← images for bug reports
```

Main skills (run-test, validate-bug, create-bug-report, generate-testcase, start-new-sprint, sprint-cleanup, jira-…, verify-bug-jira) are installed in Claude → Settings → Capabilities → Skills, not in this folder.

## TC execution flow

| Step | Who |
|---|---|
| Read sheet, validate, batch | Claude |
| Run TCs, capture evidence | Claude (Chrome) or agy if available — see `skills/delegate-tcs-antigravity.md` |
| Review FAILED/BLOCKED + spot-check | Claude |
| Write sheet (once, after review) | Claude / agy / user |
| Run log, bug reports | Claude (`create-bug-report`) |

## Conventions

- **Language:** instructions and work output (test cases, Actual Result, Notes, bugs, Jira comments) in English; reply to the user in Vietnamese.
- **Ticket file names:** `tickets/<KEY>/<type>_<YYYY-MM-DD>.<ext>` — type: `testcases`, `review`. Each TC run uses `tickets/<KEY>/runs/<YYYY-MM-DD>_<scope>/`.
- **Test case CSV:** per `guidelines/testcase-generation-prompt.txt` (all cells quoted, real line breaks in Test Steps); validate with `scripts/validate_testcases_csv.py` (`--fix` for format).
- **Markers:** `[NEEDS CLARIFICATION]` (older sheets: `[CẦN LÀM RÕ]`), `General risk: <item>` (older: `Rủi ro chung`).
- **Status:** `In-Test` (not run) · `PASSED` · `FAILED` · `BLOCKED`. Note format `[EXEC <YYYY-MM-DD> <ENV>] ...` (+ `via agy` / `verified by Claude`).
- **Sheet written once after review** (not per TC); `sheet-writeback.csv` is the backup.
- **Default environment:** `https://dev.a2zflow.ai/en/overview`. Never production.
- **Reading Jira:** always `scripts/jira_reader.py` (`--config ~/Projects/CLAUDE/jira_config.json -o jira`), per skill `jira-links-via-mcp`. No Atlassian MCP (IP-blocked). `jira_ops.py read` only for quick status/sprint/children.
- New docs Claude creates go in the folders above.
