# Template — brief ghi sheet cho agy (bước 5, option A)

```text
You are writing test results into a Google Sheet. Do not change anything else.
Sheet: <SHEET URL with gid>   Tab: <TAB>
Header row: <n>. Columns: Test Case ID = <A>, Scenario = <D>, Actual Result = <J>, Status = <L>, Note = <O>
Input: <ABS_PATH>/sheet-writeback.csv
Output: <ABS_PATH>/writeback-verify.json

For each row of the CSV:
1. Confirm the tab URL has the right spreadsheet ID and gid.
2. Go to the Test Case ID cell via the Name Box. The cell must equal the CSV Test Case ID and the Scenario cell must start with the CSV Scenario. If not, find the row with Cmd+F and check again. Never write on a mismatch: record error and skip.
3. Write Actual Result, Status, Note (Note in the CSV is the full final value — overwrite). Before typing, check that Sheets autocomplete will not extend your text; if it would, record error and skip.
4. If a data-validation warning appears, press Escape, record error, skip.
5. Re-read the three cells and compare with the CSV.
6. If you wrote into a wrong cell, undo immediately and record it.
Never use Find & Replace, never sort/filter, never touch other cells or columns.

Write writeback-verify.json: [{"id":"TC_001","row":12,"written":true,"readback_match":true,"error":""}]
Reply with only: DONE <ok>/<total>.
```
