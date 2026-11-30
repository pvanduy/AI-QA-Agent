---
name: generate-testcase
description: Use when the user asks to generate test cases (or /generate-testcase) from a Jira ticket (MART-xxx), a Jira/Confluence link, or a pasted requirement.
---

# Generate test cases

Generate test cases from a requirement, save to CSV and create a Google Sheet in Drive folder `QA Testcases`. All test case content in English; reply to the user in Vietnamese.

## Steps
1. **Requirement**:
   - Ticket key (e.g. `MART-xxx`): read with `scripts/jira_reader.py` (per skill `jira-links-via-mcp`).
   - Pasted requirement: use as is.
2. **Generate**:
   - Follow the prompt in [testcase-generation-prompt.txt](file://__PROJECT_DIR__/guidelines/testcase-generation-prompt.txt).
   - Write `tickets/<KEY>/testcases_<YYYY-MM-DD>.csv`.
3. **Validate**:
   - `python3 scripts/validate_testcases_csv.py tickets/<KEY>/testcases_<YYYY-MM-DD>.csv`.
4. **Google Sheet**:
   - Upload to a Google Sheet in Drive folder `QA Testcases` and save the link in `tickets/<KEY>/sheet-link.md`.
