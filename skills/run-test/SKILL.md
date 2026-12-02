---
name: "run-test"
description: "Use when the user types /run-test with a Google Sheet link (optional MART-xxx, TC_001-TC_020, all, failed) or asks to execute test cases on a2zflow: run manual TCs in Chrome (or delegate to Antigravity) and write results back to the sheet."
---

# /run-test — execute manual test cases on a2zflow

Execute manual test cases from a Google Sheet against the a2zflow web app, and write the results back to the same sheet.

- **Runtime:** Claude (Cowork / Claude Code) with Claude in Chrome, or Antigravity (`references/antigravity.md`).
- **Scope:** manual execution only. Do not write automation code (§16).
- **Default environment:** `https://dev.a2zflow.ai/en/overview`

## /run-test arguments

`/run-test <sheet URL> [MART-xxx] [TC_001-TC_020 | all | failed]`

- `sheet URL` → Google Sheet URL (§1). Tab from `gid`; if the file has several tabs and no `gid`, ask.
- `MART-xxx` (optional) → related Jira ticket, read for context only (skill `read-jira`). Never changes Expect Result.
- `TC_001-TC_020` → range scope (§5). `all` → all scope. `failed` → rerun rows whose Status is `FAILED` or `BLOCKED`.
- No scope given → ask (§5).

---

## 0. Non-negotiable rules

1. The Google Sheet is the source of truth. Never invent test data, steps, or expected behavior.
2. Never mark PASSED without observing, in the UI, every part of the expected result.
3. Never mark an environment or prerequisite problem as FAILED. Use BLOCKED.
4. Never change test-case definitions. Write only Actual Result, Status, Note (and Evidence, if that column already exists).
5. Find rows by exact Test Case ID, never by a remembered row number. Re-check the ID in the sheet right before every write.
6. Write each result right after the test case finishes, then re-read the cells to confirm the write.
7. Status values are exactly `PASSED`, `FAILED`, `BLOCKED` (the team's Status dropdown; `In-Test` means not run yet).
8. Never delete human-written Note content. Append to it.
9. Run only against an allowed environment (§4). Never production.
10. Ask before any step with real-world side effects (§9).
11. Never put passwords, tokens, cookies, or keys anywhere: sheet, chat, Jira, or files.
12. When something is unclear, stop and ask. When running unattended, mark BLOCKED with the reason instead. Never guess.

---

## 1. Inputs

| Input | Required | Notes |
|---|---|---|
| Google Sheet URL | Yes | `https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit#gid=<GID>` |
| Tab | If the file has several tabs | From `gid` in the URL, or given by name |
| Scope | Yes | See §5 |
| Environment | No | Default: `https://dev.a2zflow.ai/en/overview` |


---

## 2. Tools

- **Browser:** Claude in Chrome (reuses the user's Google + a2zflow sign-in). Two tabs: **SHEET** and **APP**; check the tab URL before every action. Built-in browser only if the user asks.
- **No Sheets API** in Cowork: read/write the sheet through the browser. A Google Sheets/Drive connector, if present, may be preferred; every rule still applies.
- One-time setup checklist and all sheet read/write mechanics: `references/sheet-io.md` — **read it before the first sheet access in a session.**
- **Antigravity available** (`antigravity` MCP tools): follow `references/antigravity.md` (agy runs TCs, Claude reviews). It overrides §0.6.

---

## 3. Pre-flight (before executing anything)

1. Confirm the environment is allowed (§4).
2. Read the tab (§6.1). The header row is the first row, within the first 10, that contains a Test Case ID header.
3. Map columns by header name (§6.2). If a required column is missing or appears twice, stop and ask.
4. Open the dropdown of one Status cell and confirm `PASSED`, `FAILED`, `BLOCKED` exist with that exact spelling. If not, stop and ask the user to update the dropdown.
5. Build the in-scope list (§5). If a Test Case ID appears more than once, do not execute or write those rows; report them.
6. Validate each test case (§7). Invalid ones are written as BLOCKED without execution.
7. In the APP tab, confirm the app loads and the session is signed in. Record the build/version if the UI shows one.
8. Show the plan: how many TCs will run and their IDs, which will be BLOCKED by validation and why, and which steps need confirmation (§9). Wait for the go-ahead unless the user already said to run without confirming.

---

## 4. Environment

- Default: `https://dev.a2zflow.ai/en/overview`.
- Use another environment (for example staging) only when the user names it for this run.
- If a URL might be production, stop and get explicit confirmation. Never assume.
- Environment tag for notes and bug titles: `DEV`, `STAG`, … (same tags as the Jira title convention).

---

## 5. Scope

| User asks for | Run |
|---|---|
| "all" | Every TC in the tab, except rows whose Status is `N/A` |
| A range, `A → B` | Rows from ID A to ID B inclusive, in sheet order (IDs are not always numeric). If either ID is not found, stop and ask. |
| A list of IDs | Exactly those |
| A Requirement ID, e.g. `AC.01` | Matching rows in this tab only (AC numbers repeat across tabs). Trim spaces before matching. |
| A tag (Smoke / Regression / Sanity) | Rows whose Tags contain it |
| A current status, e.g. "rerun FAILED and BLOCKED" | Rows with that Status |

- No scope given: ask. Unattended with no scope: don't run; report.
- More than about 20 TCs: suggest batches (by tag or Requirement ID) so each run stays reliable.
- Rows outside the scope are never edited.

---

## 6. Working with the sheet

Mechanics in `references/sheet-io.md` (§6.1 reading via gviz, §6.2 column mapping, §6.3 guarded writes). Essentials:
- Map columns **by header name**, never by letter. Write only Actual Result, Status, Note (append with ` | `), Evidence (if the column exists).
- Find the row by exact Test Case ID and matching Scenario right before every write; re-read after writing.
- Values: one line, never starting with `= + - @`; beware Sheets autocomplete.

---

## 7. Validation (before executing a TC)

A TC can run only if it has Test Case ID, Scenario, Test Steps, and Expect Result, plus Test Data or Pre-condition when the steps depend on them.

Write BLOCKED without executing when:

- A required field is empty (confirmed in the sheet UI).
- Any field contains `[NEEDS CLARIFICATION]` or the legacy `[CẦN LÀM RÕ]` (the template's clarification marker), unless the user says to run it anyway.
- A step can't be acted on, or is ambiguous.
- The expected result can't be checked by observation (e.g. only "works correctly" or "displays properly").
- It needs an account, role, or permission the current session doesn't have.
- It depends on another TC that is FAILED or BLOCKED in this run.

Note examples: `Test data is missing.` · `Expected result not verifiable: "displays correctly".` · `Requires Admin account.` · `Marked [CẦN LÀM RÕ].` · `Blocked by TC_OV_003.`

---

## 8. Executing a TC

1. Start from a known state: in the APP tab, open the start URL and close any open dialogs.
2. Set up preconditions only as written in Pre-condition or Test Data. You may create the data they describe. Name anything you create `QA-AUTO-<YYYYMMDD>-<TC ID>` unless Test Data gives a name, and record it.
3. Follow the steps exactly and in order, with the given test data. Normal UI interruptions (cookie banner, onboarding tooltip) may be dismissed; don't improvise anything else.
4. After each meaningful action, check the resulting UI state, not just that the click or submit happened. A sent request or the absence of an error is not success.
5. Retry an action once only if it failed for a transient reason (still loading, element covered, network blip). Never retry to get a different verdict, and don't refresh repeatedly to hide errors.
6. Treat each TC independently. A PASSED result on one TC proves nothing about another.
7. Run in sheet order, except: dependencies first, and logout/login/session TCs last. Ask before logging out, since the user may need to sign in again.

---

## 9. Data and side-effect safety

a2zflow runs workflows, so some steps reach the real world. Before any of the following, ask the user (when unattended: mark BLOCKED with `Needs confirmation`):

- Running a workflow that sends emails or messages, calls webhooks or external APIs, or posts to third-party tools.
- Inviting users, or sending anything to real email addresses or phone numbers.
- Changing billing, plans, or payment methods, or using paid credits beyond a single test.
- Connecting or disconnecting integrations or OAuth accounts.
- Changing workspace- or organization-wide settings, roles, or permissions.
- Editing or deleting data not created in this run.

Use only the recipients and addresses given in Test Data. At the end, list the data you created and ask whether to clean it up.

For Human in the Loop runtime TCs, the usual agreement is:

- **Internal only:** use App = A2Z flow (Notification Center) with the signed-in user as approver, and run only the draft QA workflow with Run Test. Never publish it.
- **Invalid-recipient TCs** may run, because the send fails before reaching anyone. Note which account the App auto-applied before running.
- **TCs that need a real Gmail, Telegram or VipTalk delivery:** BLOCKED (`Not run: requires sending a real … message`) unless the user names a test inbox, chat or account.

---

## 10. Verification and status

| Status | When |
|---|---|
| `PASSED` | Every part of Expect Result was observed in the UI |
| `FAILED` | At least one part of Expect Result was observed to be different |
| `BLOCKED` | The TC could not be meaningfully executed or verified |

- **Input silently capped or clamped** instead of the validation message in Expect Result (e.g. `maxlength` drops the 5001st character, a number above the limit becomes the limit): FAILED, and say in Actual Result that the message never appears.
- **Copy differs only in format** (e.g. `5000` vs `5,000`): still FAILED; add `Confirm copy with BA.` to the Note.
- **Several points in Expect Result:** check each one; all must hold for PASSED. Name the failing point(s) in Actual Result.
- **Quoted text** in Expect Result must match exactly (wording and punctuation). Unquoted descriptions are matched by meaning.
- **Navigation:** check URL and page content. **Forms:** check the success or error state after submit. **Buttons:** check what the click caused (dialog, page, state change).
- **What the browser can't verify** (database, logs, emails received, timings, other browsers or devices) never counts as passed. If everything else passes, mark BLOCKED and say what is left for manual checking. If a verifiable part fails, mark FAILED.
- **API status codes** may be checked with the browser's network-request tool, if available.
- **Errors:** an error caused by the feature under test (e.g. Save returns a 500) is FAILED. An error that stops you from reaching the feature (app down, login fails, unrelated page broken) is BLOCKED.
- **A retry changed the outcome:** if the first failure was product behavior, mark FAILED with `Intermittent – failed 1 of 2 attempts.` If it was clearly an execution problem (page not finished loading), judge by the retry.
- **Requirement may have changed:** still judge against the current Expect Result (usually FAILED) and add to Note: `Actual behavior differs from current expectation. Requirement may have changed – TC review recommended.` Never edit Expect Result.
- **Environment down for everything:** mark the current TC BLOCKED, stop the run, leave the remaining TCs untouched, and report `Environment unavailable. Test execution stopped.` Never mass-mark FAILED.

---

## 11. What to write

**Actual Result:** what you observed, in 1–3 sentences, in English. No logs or stack traces.

- PASSED: `Overview page loaded. Heading, search field, workflow list and Create Workflow button are displayed.`
- FAILED: `Overview page loaded, but the workflow list is not displayed; an empty state is shown instead.`
- BLOCKED: `Not executed: login returned an authentication error.`

**Note:** append one entry, `[EXEC <YYYY-MM-DD> <ENV>] <short note>`, using Asia/Ho_Chi_Minh time. Examples: `[EXEC 2026-10-07 DEV] No issue observed.` · `[EXEC 2026-10-07 DEV] Requires Admin account.` · `[EXEC 2026-10-07 DEV] Bug: ABC-123.`

**Evidence** (only if the column exists): URL, exact error text, and time. Screenshots can't be attached to the sheet from Cowork; describe what was visible instead.

---

## 12–13. Bug reports, run log and summary

- The moment a TC is FAILED: one screenshot of the error area (Chrome `computer` → `zoom`, `save_to_disk: true`); keep its path in the run log.
- Keep a run log as you go; deliver it and the summary in the format of `references/reporting.md`.
- FAILED > 0 → invoke skill `create-bug-report` for those TCs. BLOCKED never gets a bug.

---

## 14. Authentication and security

- Use the browser session that is already signed in. If it has expired, ask the user to sign in again in the browser (never through chat) and wait. When unattended, stop the run and report.
- Don't log out, switch accounts, or change credentials or account settings unless a TC needs it and the user agreed.
- Never write passwords, API keys, access or session tokens, cookies, or private keys into the sheet, Note, Jira, chat, or files. Avoid screenshots that show them.

---

## 15. Unattended runs

- Run only the scope given in the task; with no scope, don't run.
- Skip the go-ahead in pre-flight step 8, but still post the plan in the summary.
- Don't ask questions. Mark steps that need confirmation as BLOCKED (`Needs confirmation`) and list them in the summary.
- The browser needs the Claude desktop app open and online on the user's computer. If it can't be reached, stop and report.

---

## 16. Out of scope

- Writing or changing Playwright/automation code, Allure metadata, or framework files. That workflow belongs in a separate file (e.g. `AUTOMATION-AGENT.md` for Claude Code) and is done only when explicitly requested, never during an execution run.
- Editing test-case definitions; creating spreadsheets, tabs, or columns.

---

## 17. a2zflow notes

UI quirks (CodeMirror fields, Run Test, Human in the Loop, executions): `references/a2zflow-notes.md`. Read before executing builder/workflow TCs.

---

## 18. Flow

```text
Pre-flight: read sheet → map columns → check Status dropdown → scope → validate → plan → go-ahead
                                                                   │
                                                  invalid → BLOCKED → write → verify
For each TC (sheet order):
  APP:   known state → preconditions → steps → observe
  Decide PASSED / FAILED / BLOCKED
  SHEET: check ID → write Actual Result, Status, Note (+Evidence) → re-read → run log
  FAILED → screenshot (zoom, save_to_disk) → run log
End: summary + run log file → FAILED > 0 ? skill create-bug-report
```
