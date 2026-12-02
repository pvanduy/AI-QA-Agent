# run-test reference — sheet-io.md

Loaded on demand by skill `run-test`. Section numbers match its SKILL.md.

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
