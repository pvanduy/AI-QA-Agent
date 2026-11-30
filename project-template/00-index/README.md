# A2Z — QA Context Index

Project dùng cho QA a2zflow: **review requirement → define TCs → execute TCs → verify bug → generate test script**.
Cập nhật cấu trúc: 2026-10-31 — v2: chạy TC theo mô hình Claude điều phối / agy thực thi (xem "Luồng chạy TC").

## Cấu trúc

```
00-index/README.md                   ← file này (index + quy ước)
guidelines/                          ← chuẩn của team, ít thay đổi
  QA_QC-Working-Guideline.md
  testcase-generation-prompt.txt
skills/                              ← hướng dẫn cho Claude/agent
  jira-reader-python.md
  jira-links-via-mcp.md
  verify-bug-jira.md
  execute-tcs-agent.md
  delegate-tcs-antigravity.md
templates/                           ← mẫu cho luồng Claude + agy
  agy-brief.md  agy-results.schema.json  agy-sheet-write-brief.md
  sheet-writeback.csv  run-log.md
setup/
  antigravity-setup.md
scripts/
  jira_reader.py
  jira_ops.py                        ← thao tác Jira (epic sprint, task QC, đọc/xoá)
  validate_testcases_csv.py          ← kiểm tra CSV test case trước khi import Sheets
  sprint_cleanup.py                  ← dọn file cũ khi start new sprint (plan → apply --confirm)
jira-out/                            ← output của jira_ops.py (latest.md, plan_*.json)
tickets/<KEY>/                       ← output theo từng Jira ticket
  testcases_<YYYY-MM-DD>.csv
  run-log_<batch>_<YYYY-MM-DD>.md     ← run cũ (trước v2)
  runs/<YYYY-MM-DD>_<scope>/          ← run mới (v2)
    plan.md  sheet-writeback.csv  writeback-verify.json  run-log.md  bug-drafts.md
    batch-NN/  brief.json  status.json  results.json  review.json  evidence/
```

## Luồng chạy TC (v2)

| Bước | Ai làm | Token Claude |
|---|---|---|
| Đọc sheet, validate, chia batch | Claude | Thấp |
| Chạy TC, chụp evidence | agy | 0 |
| Chờ kết quả | Claude (status) | Rất thấp |
| Review FAILED/BLOCKED + spot-check | Claude | Trung bình, chỉ với số ít TC |
| Ghi sheet | agy (A) hoặc user (B) | Gần 0 |
| Run log, bug draft | Claude | Thấp |

Chi tiết: `skills/delegate-tcs-antigravity.md`. Không có antigravity → `skills/execute-tcs-agent.md` (Claude tự làm hết).

## Danh mục

| Path | Dùng khi |
|---|---|
| `guidelines/QA_QC-Working-Guideline.md` | Chuẩn viết TC, coverage, severity, review checklist, format bug Jira |
| `guidelines/testcase-generation-prompt.txt` | Prompt sinh TC từ requirement → CSV import Google Sheets (14 cột). Dùng bởi lệnh `/generate-testcase` (v2 2026-11-16: coverage inventory, quy tắc A–D, checklist rủi ro chung). Lệnh tự tạo Google Sheet trong Drive folder `QA Testcases` (https://drive.google.com/drive/folders/1smaS6vFlVJVwQtXYj4lDF_SVfjhzvYP0); link mỗi lần ghi ở `tickets/<KEY>/sheet-link.md` |
| `skills/jira-reader-python.md` | (Cũ, đã gộp vào `jira-links-via-mcp`) |
| `skills/jira-links-via-mcp.md` | Đọc Jira bằng `scripts/jira_reader.py` (mặc định) |
| `skills/verify-bug-jira.md` | Retest bug READY FOR TESTING, chụp evidence, viết comment Jira |
| `skills/execute-tcs-agent.md` | Chạy TC từ Google Sheet trên a2zflow, ghi kết quả về sheet |
| `skills/delegate-tcs-antigravity.md` | **v2** — luồng 6 bước: Claude validate/review/log, agy chạy + chụp evidence + ghi sheet (A) |
| `templates/*` | Brief + schema cho agy, mẫu writeback CSV, mẫu run log |
| `setup/antigravity-setup.md` | Cài agy, gắn MCP vào Cowork/Claude Code, smoke test, lỗi hay gặp |
| `scripts/jira_ops.py` | Thao tác Jira thay cho Antigravity: `epics N`, `qc-tasks KEY...` → bảng review + plan → `apply <plan>`. Output ở `jira-out/` |
| `scripts/validate_testcases_csv.py` | Kiểm tra CSV test case (header, bọc `"`, Step xuống dòng thật, Requirement ID, giá trị cột); `--fix` để bọc lại `"` và đổi `\n` chữ |
| `scripts/jira_reader.py` | Bản gốc script đọc Jira (khôi phục khi máy mất file) |
| `tickets/MART-2251/testcases_2026-10-29.csv` | TC auto-purge Trash 90 ngày (đã execute) |
| `tickets/MART-3124/run-log_batch5_2026-10-30.md` | Run log Edit Output / Pin Test Data, batch 5 + bug draft TC-085 |
| `tickets/MART-3124/testcases_2026-10-27.csv` | 116 TC Edit Output / Pin Test Data |
| `tickets/MART-3231/testcases_2026-11-16.csv` | 41 TC Extract Structured Data – Optional Field Values (AI & Anthropic Claude) |

## Quy ước

- **Đặt tên file ticket:** `tickets/<KEY>/<loại>_<YYYY-MM-DD>.<ext>` — loại: `testcases`, `review`. Mỗi lần chạy TC dùng thư mục `tickets/<KEY>/runs/<YYYY-MM-DD>_<scope>/` (v2).
- **CSV test case:** theo `guidelines/testcase-generation-prompt.txt` (mọi cell bọc `"`, Test Steps xuống dòng thật).
- **Status:** `In-Test` (chưa chạy) · `PASSED` · `FAILED` · `BLOCKED`. Note dạng `[EXEC <YYYY-MM-DD> <ENV>] ...` (+ `via agy` / `verified by Claude`).
- **Sheet ghi một lần sau review** (không ghi từng TC); `sheet-writeback.csv` là bản backup.
- **Môi trường mặc định:** `https://dev.a2zflow.ai/en/overview`. Không bao giờ production.
- **Đọc Jira:** luôn dùng `scripts/jira_reader.py` (`--config ~/Projects/CLAUDE/jira_config.json -o jira`), theo skill `jira-links-via-mcp`. Không dùng Atlassian MCP (bị chặn IP). `jira_ops.py read` chỉ để xem nhanh status/sprint/children.
- Doc mới do Claude tạo đặt đúng thư mục ở trên, không để ở `claude/`.
