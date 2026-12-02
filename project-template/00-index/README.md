# QA project index — a2zflow

Flow: **requirement → test cases → execute → bugs → verify fixes**. Rules: `CLAUDE.md`.

## Layout

```
CLAUDE.md                          rules (read first)
00-index/README.md                 this file
guidelines/
  QA_QC-Working-Guideline.md       team standard (TC writing, severity, bug format)
  testcase-generation-prompt.txt   prompt used by /generate-testcase (Claude and OpenAI)
scripts/                           stdlib Python — see "Running scripts" in CLAUDE.md
templates/                         sheet-writeback.csv, run-log.md

jira/<KEY>.md                      jira_reader.py output
jira-out/                          jira_ops.py output (latest.md, plan_*.json)
tickets/<KEY>/
  testcases_<YYYY-MM-DD>.csv       sheet-link.md   requirement.md (pasted requirements)
  runs/<YYYY-MM-DD>_<scope>/       plan.md  run-log.md  sheet-writeback.csv  bug-drafts.md
    batch-NN/                      brief.json status.json results.json review.json evidence/
  bugs/<TC_ID>.png  <TC_ID>_bug.md
```

Claude skills are installed in Claude → Settings → Capabilities → Skills (from the repo's `dist/`), not in this folder.

## TC execution — who does what

| Step | Who |
|---|---|
| Read sheet, validate, batch, plan | Claude |
| Run TCs, capture evidence | Claude (Chrome) |
| Review FAILED/BLOCKED + spot-check | Claude |
| Write sheet | Claude or user |
| Run log, bug reports | Claude (`create-bug-report`) |

## Conventions

See **Conventions** in `CLAUDE.md`. New docs Claude creates go in the folders above.
