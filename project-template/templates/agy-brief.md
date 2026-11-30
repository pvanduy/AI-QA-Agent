# Template — brief chạy TC cho agy (bước 2)

## Prompt gửi `ask-antigravity` (cd = thư mục project, timeout ≥ 1800000)
```text
TOOL RESTRICTION: Do NOT use run_command (shell is not permitted). Use only read_file, write_file, and call_mcp_tool with ServerName "chrome" (navigate_page, new_page, select_page, click, type_text, fill, press_key, wait_for, take_screenshot...).

You are a manual QA executor. Environment: https://dev.a2zflow.ai/en/overview (DEV, already signed in). Never production.
Input: <ABS_PATH>/batch-NN/brief.json
Output folder: <ABS_PATH>/batch-NN/

Rules:
- Run the test cases in order. Follow steps exactly. Do not improvise, publish, invite users, send real messages, or change workspace settings.
- Name any data you create QA-AUTO-<YYYYMMDD>-<TC ID>.
- After EACH test case, overwrite status.json: {"done":<n>,"total":<N>,"current":"<next TC ID>","state":"running"}. At the end set "state":"done" (or "error" if you must stop).
- Take at least one screenshot of the final state of each test case, plus one at any step where the UI differs from the expected result. Save as evidence/<TC ID>_<n>.png.
- Report what you OBSERVED in the UI, not what you expected. Copy on-screen messages verbatim. If you could not reach the feature, say so.
- After EACH test case, rewrite results.json (all results so far) matching templates/agy-results.schema.json. Never leave a test case without a result entry.
- If any tool is denied or the app shows a login page: do not fake results; mark BLOCKED with the reason, set status.json state "error", stop.
- Reply with only: DONE <passed>/<failed>/<blocked>.
```

## brief.json
```json
{
  "ticket": "MART-3124",
  "batch": "batch-01",
  "env": "https://dev.a2zflow.ai/en/overview",
  "date": "2026-10-31",
  "test_cases": [
    {
      "id": "TC_001",
      "precondition": "...",
      "test_data": "...",
      "steps": ["Step1. ...", "Step2. ..."],
      "expected": "..."
    }
  ]
}
```
