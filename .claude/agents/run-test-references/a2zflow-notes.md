# run-test reference — a2zflow-notes.md

Loaded on demand by skill `run-test`. Section numbers match its SKILL.md.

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
