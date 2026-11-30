---
name: "run-test"
description: "Use when the user types /run-test with a Google Sheet link (optional MART-xxx, TC_001-TC_020, all, failed) to run manual test cases on a2zflow and write results to the sheet."
---

# QA Test Execution Agent — a2zflow (Claude Cowork)

Execute manual test cases from a Google Sheet against the a2zflow web app, and write the results back to the same sheet.

- **Runtime:** Claude Cowork. Both the Google Sheet and the app are used through the browser.
- **Scope:** manual execution only. Do not write automation code (§16).
- **Default environment:** `https://dev.a2zflow.ai/en/overview`

## /run-test arguments

`/run-test <sheet URL> [MART-xxx] [TC_001-TC_020 | all | failed]`

- `sheet URL` → Google Sheet URL (§1). Tab from `gid`; if the file has several tabs and no `gid`, ask.
- `MART-xxx` (optional) → related Jira ticket, read for context only (per CLAUDE.md Jira rules). Never changes Expect Result.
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

Example request:

```text
Run test cases per EXECUTE-TCS-AGENT.md.
Sheet: <URL>   Tab: Overview   Scope: TC_OV_001 → TC_OV_010
```

---

## 2. Tools in Cowork

**Browser.** Use Claude in Chrome: it reuses the user's existing Google and a2zflow sign-in. The built-in browser is isolated and asks for both sign-ins again (Google shows "Verify it's you"), so use it only if the user asks. Keep two tabs and check the tab's URL before every action:

- **SHEET tab:** the Google Sheet.
- **APP tab:** a2zflow.

**No Sheets API.** No Google Sheets connector is available, and the Cowork cloud sandbox cannot reach docs.google.com. Do not try gcloud, curl, Python, or Apps Script, and never ask the user for tokens or keys. If a Google Sheets/Drive connector becomes available in the session, prefer it for reading and writing; every rule below still applies.

**Jira** (Atlassian connector, if connected): used for bug drafts for FAILED TCs (§12). Create issues only after the user confirms.

### One-time setup (done by the user)

- [ ] Signed in to Google, with edit access to the sheet, in the browser Claude uses.
- [ ] Signed in to the a2zflow environment with the test account, in the same browser.
- [ ] The Status dropdown includes `PASSED`, `FAILED`, `BLOCKED`. If `BLOCKED` is missing, ask the user; with their OK, add it through Data > Data validation on the whole Status range (editing from one cell's dropdown chip changes only that cell).
- [ ] Site access approved for `docs.google.com` and the a2zflow host when the browser asks.

If any item is missing, tell the user exactly what is needed and wait. Do not work around it.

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

### 6.1 Reading

Use the first method that works:

1. **gviz query from the SHEET tab (preferred).** Run JavaScript in the SHEET tab:
   `fetch('/spreadsheets/d/<SPREADSHEET_ID>/gviz/tq?tqx=out:json&headers=1&gid=<GID>&tq=' + encodeURIComponent("select A,D,L where L <> 'PASSED'"), {credentials: 'include', headers: {'X-DataSource-Auth': 'true'}})`
   Without the `X-DataSource-Auth` header the response is `access_denied`. Strip the wrapper around the JSON, then read `table.rows[i].c[j].v`. Query only the columns you need.
2. **Data view.** Open `https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/gviz/tq?tqx=out:html&headers=1&gid=<GID>` in a separate tab and read it as page text.
3. **Sheet UI.** Select a cell through the Name Box and read the formula bar (`#t-formula-bar-input`). Use this for spot checks.
4. **Export.** Ask the user to attach the tab as CSV or XLSX. Treat it as a snapshot: IDs are still checked in the sheet before every write.

gviz results can lag a few seconds behind a write: when verifying, retry up to 3 times, 2–3 s apart.

The browser tool hides tool output that looks like a cookie or query string (`a=b;`, `?a=b&c=d`). When returning page text, replace `=`, `;`, `&`, `?` with look-alike characters, or compare inside the page and return only true/false.

Then check that the number of TC rows and the first and last Test Case IDs match the sheet UI. If they don't, stop.

Known limits of gviz and the data view: they may blank out a cell whose type differs from the rest of its column, and it may join multi-line cells into one line (split steps on the `Step1.`, `Step2.` … prefixes). Before marking a TC BLOCKED for a missing value, confirm in the sheet UI that the cell is really empty.

### 6.2 Column mapping

Match headers ignoring case, extra spaces, and line breaks. Never rely on fixed column letters: column order differs between team templates, and Actual Result sits before Expect Result.

| Field | Accepted headers | Use |
|---|---|---|
| Test Case ID | Test Case ID, TC ID | Required |
| Requirement ID | Requirement ID | Scope |
| Type | Type | Read only |
| Scenario | Scenario | Required |
| Pre-condition | Pre-condition, Precondition | Read if present |
| Test Data | Test Data | Required when the steps need it |
| Test Steps | Test Steps, Steps | Required |
| Actual Result | Actual Result | **Write** |
| Expect Result | Expect Result, Expected Result | Required |
| Severity | Severity | Summary ordering |
| Tags | Tags | Scope |
| Automation Candidate | Automation Candidate | Read only |
| Status | Status | **Write** |
| Owner | Owner | Read only |
| Note | Note, Notes | **Append** |
| Evidence | Evidence | **Write**, only if the column already exists |

Other columns may exist; leave them alone. Never add, remove, reorder, sort, filter, or reformat rows or columns, and never change data validation.

### 6.3 Writing (sheet UI)

For each finished TC:

1. Switch to the SHEET tab and confirm the URL has the right spreadsheet ID and `gid`.
2. Go to the TC's ID cell: click the Name Box (the cell-reference box left of the formula bar), type the cell, e.g. `A12`, and press Enter. Candidate row = header row + the TC's position in the data view.
   - The formula bar must show exactly the Test Case ID, and the Scenario cell in that row must match what you read.
   - If not, find the row with Cmd+F (Mac) / Ctrl+F (Windows) and check again. Never write on a mismatch.
3. Write the target cells in that row (Name Box → cell → type → Enter):
   - **Actual Result:** overwrite.
   - **Status:** overwrite with `PASSED`, `FAILED`, or `BLOCKED`.
   - **Evidence** (if the column exists): overwrite.
   - **Note:** append. If the cell is empty, type the entry. If not, save the current text, press F2 to edit (the cursor goes to the end), confirm edit mode (`document.activeElement.id === 'waffle-rich-text-editor'`), type ` | ` and the entry, then press Enter.
4. Value rules:
   - One line, no line breaks.
   - Never start a value with `=`, `+`, `-`, or `@`; Sheets reads it as a formula.
   - **Autocomplete:** if the typed text is the start of a value already in that column, Enter accepts Sheets' suggestion and silently adds the rest. Before typing, check that no value in the column starts with your text; if one does, reword yours.
   - If a data-validation warning or error appears, press Escape and report it. Don't force the value.
5. Verify: re-read A, Actual Result, Status and Note (gviz, with retries) and compare with what you wrote; Note must equal the original text + ` | ` + your entry. If something is wrong, fix it once. If it is still wrong, stop writing, keep the result in the run log (§13), and tell the user.
6. If you wrote into the wrong cell, undo at once (Cmd+Z / Ctrl+Z), confirm the original value is back, and report it.
7. Never use Replace in Find & Replace, and never edit any cell other than the target cells.

**Guarded batches.** Do each TC as one browser batch: Name Box → cell → a JavaScript check (Name Box shows the expected cell; the ID cell equals the Test Case ID; Scenario starts with the expected text) → type → Enter, for each target cell, then the verify step. A failed check throws and stops the batch before anything is typed into the wrong cell.

**After a browser disconnect** ("did not respond", "extension disconnected"): wait 20–45 s, reload the tab list, then re-read the affected rows before re-running anything, so a Note is never appended twice.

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

Needs TC review: <unclear steps/expected, [NEEDS CLARIFICATION], requirement may have changed>
Sheet write problems: <none / list>
Test data created: <list>
Bug reports: <list, from create-bug-report>
```

If everything passed: `All requested test cases passed successfully.`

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

## 17. a2zflow notes (Human in the Loop, build v0.19.2, 2026-10-07)

**Editing nodes**

- Node fields are CodeMirror editors that appear only after a click. Click the field, check that focus is inside the field under the right label, select all and delete, then insert text with `document.execCommand('insertText', false, text)`.
- Selecting an App applies the default connected account automatically (toast "Default account has been applied successfully"). Check which account it is before any run.
- An action node can't run without a trigger. Use a Web Form trigger (Human Input) for test runs.
- The editing session ends after 15 minutes without changes; click **Edit here** to resume.
- Clicks that land outside the open node panel close it. Take a screenshot before clicking in side lists (Select App, Select Value).

**Running**

- **Run Test** (bottom toolbar) opens the test form in a new tab. Fill and submit it there. If clicks don't reach that background tab, set the input with the native value setter plus an `input` event, then click Submit from JavaScript.
- Newly opened tabs can show a "Claude is active in this tab group" overlay that swallows the first click. Check focus before typing.
- Only the workflow-level **Run Test** creates the A2Z flow Notification Center item. The node panel's **Test** creates none, so the approver can't respond.
- In one run, only the first Human in the Loop node got a Notification Center item; a second one could only time out.
- Clicking the Notification Center item opens the Public URL (`/en/approvals/<executionId>…`) in a new tab.
- Test-mode timeout: `wait_till` = request time + 5 min, and the node timed out 352–562 s after the request (not 60 s).
- Execution status: the Executions tab (Waiting / Succeeded / Error) and the Logs panel of each node. The builder polls `/api/v1/executions/<id>`; to read the full output, wrap `fetch`/XHR in the page and keep copies of those responses. Never extract or reuse auth tokens.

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