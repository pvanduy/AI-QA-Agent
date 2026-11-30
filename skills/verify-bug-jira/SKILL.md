---
name: "verify-bug-jira"
description: "Use when asked to verify/retest/validate a Jira bug (link or key like MART-3190, status READY FOR TESTING) on a2zflow: read ticket, retest in Chrome, capture evidence, draft the Jira comment."
---

# Verify (retest) a Jira bug on a2zflow

Goal: read bug → retest on the environment → capture evidence → write the Jira comment in the team template (ACCEPT PASSED / REOPEN). Never write to Jira yourself.

## 1. Read the ticket
Use `scripts/jira_reader.py` in project `__PROJECT_NAME__`, per skill `jira-links-via-mcp`. No Atlassian MCP (IP-blocked); no Chrome for reading Jira.
1. Fresh `jira/<KEY>.md` exists → read it: `cd $HOME/mnt/__PROJECT_NAME__ && cat jira/<KEY>.md`.
2. Otherwise try in `device_bash`:
   `cd $HOME/mnt/__PROJECT_NAME__ && env -u JIRA_BASE_URL -u JIRA_EMAIL -u JIRA_API_TOKEN python3 scripts/jira_reader.py <KEY> --config ~/Projects/CLAUDE/jira_config.json -o jira`
   - `Tunnel connection failed: 403` / `403 from proxy` (egress blocks atlassian.net) → give the user this Terminal command and wait for "xong":
     ```bash
     cd __PROJECT_DIR__ && unset JIRA_BASE_URL JIRA_EMAIL JIRA_API_TOKEN && python3 scripts/jira_reader.py <KEY> --config ~/Projects/CLAUDE/jira_config.json -o jira
     ```
   - Need images/video from the bug → add `--download-attachments`, then `device_stage_files` + Read.
   - Config: `~/Projects/CLAUDE/jira_config.json`. Only check token length/prefix (~192, `ATATT`); NEVER print it.
3. Read `jira/<KEY>.md` (description, AC, comments, attachments, issuelinks, parent).

## 2. Analyze before testing
Extract: environment (title tag, e.g. `[DEV STAGE]`), screen/feature, Steps to Reproduce, Expected (text in backticks/quotes must match exactly), old Actual, and **comments** (often clarify the requirement, e.g. "500 characters including spaces", FE/BE scope).
Retest checklist:
- Main case following the ticket's steps.
- Boundary: limit (N), N+1, back to N (error must disappear).
- Input variants: real typing vs paste; Vietnamese diacritics/spaces.
- Input silently truncated/clamped instead of showing a message → FAILED.
- Not checkable via UI (BE/API, DB, email) → mark "not covered", never PASSED.
Unclear whether the user wants a retest or just TCs → ask with AskUserQuestion.

## 3. Retest in Chrome (Claude in Chrome)
- Load Chrome tools once (tabs_context_mcp, navigate, computer, find, javascript_tool, get_page_text). New tab.
- Default `https://dev.a2zflow.ai/en/overview`; other environments only if the user says. Never production.
- Sign In page: do NOT click sign-in yourself (even with Chrome autofill). Ask the user to sign in and wait for "ok".
- a2zflow builder:
  - Action nodes are disabled without a trigger → add Human Input › Web Form first (search "Form"), then click `+` on the handle to add the node under test (e.g. search "Extract" → AI › Extract Structured Data).
  - CodeMirror fields: click the field, check `document.activeElement.classList.contains('cm-content')`, then `document.execCommand('selectAll'); document.execCommand('insertText', false, text)`. Build exact-length strings with repeat (e.g. `'ab c '.repeat(100)` = 500).
  - Add 1 character with a real key press (`cmd+End` then type) to test typing events.
  - Verify with JS: editor content length and `document.body.innerText.match(/<expected message>/)`.
- Don't Publish, don't Run workflows that send externally, don't change workspace settings. Record every node/data created.

### 3a. Required field + empty value/expression at runtime (e.g. MART-3171)
Reuse the existing DEV fixture workflow; do NOT create new or delete:
- **QA-MART-3171-retest** — `https://dev.a2zflow.ai/en/workflow/d88503ab-3ed8-456e-b441-9708a8e67e19`
- Structure: `Schedule Trigger` → `CSV › Convert CSV to JSON` (CSV Text = `1,2` / `2,` → column `2` of the first row is empty) → node under test (currently `AI › Summarize Text`).
- Field under test = variable block `data[0]['2']` (insert via the field's `+` button; typing `{{ }}` by hand becomes plain text) + `""` → evaluates to an empty string.
- Change the AI node's Action (Summarize / Chat / Classify / Extract…) or swap in another node at the end if the ticket targets a different node; keep Schedule Trigger + CSV.
- Run: click **Run Test** on the toolbar (no form submit needed). Check both Logs › node › OUTPUT and the node's **Test › Output** tab show the expected message (e.g. `Prompt field is required`).
- Besides runtime, also test on the Configure tab: clear the field and whitespace-only → required error (e.g. `Prompt is required.`) and the Test tab is unreachable.
- After testing, restore the field to `data[0]['2']""` for reuse.

## 4. Evidence
- Per case, `computer` action `zoom` on panel + node (same region and scale across cases) with `save_to_disk: true`.
- Default **1 image per case** — exactly where the ticket's Expected points. Extra images only when truly needed and labeled by case; the summary table is always 1 row = 1 case.
- Copy to `/mnt/user-data/outputs/<KEY>_evidence/` with clear names: `01_<case>.png`, `02_<case>.png`…; `SendUserFile` then `device_commit_files` to `__HOME__/Projects/CLAUDE/jira/<KEY>_evidence/`.
- Tell the user the folder path and case → file mapping.
- **Show images in chat for copying**: always call `SendUserFile` with ALL evidence images in one call, `display: "render"`, `status: "normal"`, `caption` with a short mapping (e.g. `01 = File tooltip; 02 = Select Input Source panel`). Files written with `cp` don't show in chat, so this is mandatory — the user needs to see the images right away to drag them into Jira's Evidence column.

## 5. Verdict
- PASSED: every Expected point observed on the UI.
- FAILED (REOPEN): at least one point differs (wrong text, no error, silent truncation, error not cleared at N).
- BLOCKED: feature unreachable (env down, no permission) — not FAILED.

## 6. Jira comment (user pastes it)
In English. MANDATORY rules:
- **Steps** column: numbered `Step 1:`, `Step 2:`, `Step 3:`… with **each step on its own line (real line break)**. Last step is always `Verify that ...` with the expected text kept in `backtick`. No `-` bullets, no literal `<br>`.
- The comment's last line is always `Thanks,`.

Markdown tables can't hold real line breaks, so export the comment as HTML `<KEY>_comment.html` in the evidence folder (HTML table, steps separated by `<br>` so they render as real line breaks), write it with `Write` to `/mnt/user-data/outputs/<KEY>_evidence/` then `device_commit_files` to `__HOME__/Projects/CLAUDE/jira/<KEY>_evidence/`. Tell the user: open in a browser → `Cmd+A`, `Cmd+C` → paste into the Jira comment box (table and line breaks kept). A text preview may be shown in chat.

Template:

```
Hi all,

ACCEPT PASSED on <DD/MM/YYYY>

| Case | Steps | Evidence |
| <case name> | Step 1: <step>
               Step 2: <step>
               Step 3: Verify that <expected in `backtick`> | [Screenshot – <case>] |

Env: DEV (dev.a2zflow.ai)
Note: <not covered, e.g. BE validation>

Thanks,
```
- FAILED: replace the status with `REOPEN`, add an Actual column/row for failed cases.
- Remind the user: green lozenge via `/status` in Jira; drag images from the evidence folder into the Evidence column; @mentions must be retyped in Jira.
- Use `addCommentToJiraIssue` / `transitionJiraIssue` only when the user explicitly asks and the MCP works.

## 7. Finish
Short summary: per-case results (table, 1 row = 1 case), not-covered points, test data created on the env, and ask whether to delete it (except the §3a fixture workflow — always keep).
Before sending the summary, confirm the evidence images were shown in chat (§4 `SendUserFile`); if not, send them now.
Reply to the user in Vietnamese.
