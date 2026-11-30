# A2Z — QA Context Index

Project QA a2zflow: **review requirement → define TCs → execute TCs → verify bug → bug report**.
Cập nhật cấu trúc: 2026-11-30.

## Cấu trúc

```
CLAUDE.md                            ← quy tắc cho Claude (đọc đầu tiên)
GEMINI.md                            ← quy tắc cho Antigravity (agy)
00-index/README.md                   ← file này (index + quy ước)
guidelines/                          ← chuẩn của team, ít thay đổi
  QA_QC-Working-Guideline.md
  testcase-generation-prompt.txt
skills/                              ← tài liệu tham khảo cho skill Claude
  execute-tcs-ref/                   ← sheet-io.md, reporting.md, a2zflow-notes.md (dùng bởi run-test)
  start-new-sprint-detail.md         ← chi tiết 3 bước "start new sprint"
  delegate-tcs-antigravity.md        ← luồng v2: Claude điều phối, agy chạy TC
.agents/skills/                      ← skill cho agy
templates/                           ← brief/schema cho agy, sheet-writeback.csv, run-log.md
setup/antigravity-setup.md           ← cài agy
scripts/
  jira_reader.py                     ← đọc ticket (description, AC, comment, attachment)
  jira_ops.py                        ← thao tác Jira: epic sprint, task QC, bug/task, đọc/xoá
  validate_testcases_csv.py          ← kiểm tra CSV test case trước khi import Sheets
  sprint_cleanup.py                  ← dọn file cũ khi start new sprint (plan → apply --confirm)
jira/<KEY>.md                        ← output của jira_reader.py
jira-out/                            ← output của jira_ops.py (latest.md, plan_*.json)
tickets/<KEY>/                       ← output theo từng Jira ticket
  testcases_<YYYY-MM-DD>.csv  sheet-link.md
  runs/<YYYY-MM-DD>_<scope>/          ← mỗi lần chạy TC
    plan.md  sheet-writeback.csv  writeback-verify.json  run-log.md  bug-drafts.md
    batch-NN/  brief.json  status.json  results.json  review.json  evidence/
  bugs/<TC_ID>.png                   ← ảnh cho bug report
```

Skill chính (run-test, validate-bug, create-bug-report, generate-testcase, start-new-sprint, sprint-cleanup, jira-…, verify-bug-jira) cài trong Claude → Settings → Capabilities → Skills, không nằm trong folder này.

## Luồng chạy TC

| Bước | Ai làm |
|---|---|
| Đọc sheet, validate, chia batch | Claude |
| Chạy TC, chụp evidence | Claude (Chrome) hoặc agy nếu có — xem `skills/delegate-tcs-antigravity.md` |
| Review FAILED/BLOCKED + spot-check | Claude |
| Ghi sheet (một lần sau review) | Claude / agy / user |
| Run log, bug report | Claude (`create-bug-report`) |

## Quy ước

- **Đặt tên file ticket:** `tickets/<KEY>/<loại>_<YYYY-MM-DD>.<ext>` — loại: `testcases`, `review`. Mỗi lần chạy TC dùng `tickets/<KEY>/runs/<YYYY-MM-DD>_<scope>/`.
- **CSV test case:** theo `guidelines/testcase-generation-prompt.txt` (mọi cell bọc `"`, Test Steps xuống dòng thật); kiểm tra bằng `scripts/validate_testcases_csv.py` (`--fix` để sửa format).
- **Status:** `In-Test` (chưa chạy) · `PASSED` · `FAILED` · `BLOCKED`. Note dạng `[EXEC <YYYY-MM-DD> <ENV>] ...` (+ `via agy` / `verified by Claude`).
- **Sheet ghi một lần sau review** (không ghi từng TC); `sheet-writeback.csv` là bản backup.
- **Môi trường mặc định:** `https://dev.a2zflow.ai/en/overview`. Không bao giờ production.
- **Đọc Jira:** luôn dùng `scripts/jira_reader.py` (`--config ~/Projects/CLAUDE/jira_config.json -o jira`). Không dùng Atlassian MCP (bị chặn IP). `jira_ops.py read` chỉ để xem nhanh status/sprint/children.
- Doc mới do Claude tạo đặt đúng thư mục ở trên.
