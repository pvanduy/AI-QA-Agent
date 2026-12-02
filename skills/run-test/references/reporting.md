# run-test reference — reporting.md

Loaded on demand by skill `run-test`. Section numbers match its SKILL.md.

## 12. Bug reports for FAILED TCs → skill `create-bug-report`

- **During the run:** the moment a TC is FAILED, take one screenshot of the error area with Claude in Chrome `computer` action `zoom` and `save_to_disk: true`, and keep its path in the run log for that TC.
- **After the run** (summary + run log delivered), if at least one TC is FAILED, invoke the `create-bug-report` skill for those TCs. It writes each bug in the team format (title `[DEV STAGE][<Feature>] <summary>`, description, Steps to Reproduce, Expected Result, Actual Result, screenshot), saves them under `tickets/<KEY>/bugs/`, and creates Jira issues only after the user confirms, then appends `Bug: <KEY>` to the Note.
- BLOCKED TCs never get a bug report.

---

## 13. Run log and final summary

Keep a run log as you go: TC ID, Status, Actual Result, Note, and whether the sheet write was verified. Deliver it as a file at the end; it is the backup if a sheet write fails.

```text
Test Execution Summary — <spreadsheet> / <tab>
Environment: <URL> · Build: <if visible> · Run: <YYYY-MM-DD HH:mm> ICT
Scope: <as requested>

Total in scope: X | PASSED: X | FAILED: X | BLOCKED: X | Not executed: X

Failed (highest severity first):
- <TC ID> – <Scenario> – <Severity> – <what differed>

Blocked:
- <TC ID> – <Scenario> – <reason>

Not executed:
- <TC ID> – <reason>

Needs TC review: <unclear steps/expected, [CẦN LÀM RÕ], requirement may have changed>
Sheet write problems: <none / list>
Test data created: <list>
Bug reports: <list, from create-bug-report>
```

If everything passed: `All requested test cases passed successfully.`
