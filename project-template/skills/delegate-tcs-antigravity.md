---
name: delegate-tcs-antigravity
description: Use when executing a2zflow test cases and the antigravity MCP tools are available. Claude validates, batches, reviews only FAILED/BLOCKED plus spot-checks, and writes the run log and bug drafts; Antigravity (agy) runs the TCs, captures evidence and (option A) writes the sheet.
---

# Delegate TC execution to Antigravity — v2 (2026-10-31)

Mở rộng skill `run-test` (agy: skill `execute-tcs-agent`). Mọi quy tắc trong file đó vẫn áp dụng (§0, §7, §9, §10, §11, §12), **trừ** 3 điểm file này ghi đè:
1. agy thao tác UI và chụp evidence (không phải Claude).
2. Sheet được ghi **sau review, theo lô** (ghi đè §0.6 "ghi ngay sau mỗi TC"); `sheet-writeback.csv` + run log là bản backup.
3. Người ghi sheet là agy (option A) hoặc user (option B), không phải Claude.

Nguyên tắc: Claude chỉ tiêu token ở chỗ cần phán đoán. Việc lặp lại (click, chụp, gõ vào sheet) giao cho agy hoặc người.
Setup: `setup/antigravity-setup.md`. Mẫu: `templates/`.

## 1. Phân công

| # | Bước | Ai làm | Token Claude | Output trong thư mục run |
|---|---|---|---|---|
| 1 | Đọc sheet, validate, chia batch | Claude | Thấp | `plan.md`, `batch-NN/brief.json` |
| 2 | Chạy TC, chụp evidence | agy | 0 | `batch-NN/results.json`, `status.json`, `evidence/` |
| 3 | Chờ kết quả | Claude (status) | Rất thấp | — |
| 4 | Review FAILED/BLOCKED + spot-check | Claude | Trung bình, chỉ số ít TC | `batch-NN/review.json` |
| 5 | Ghi sheet | agy (A) hoặc user (B) | Gần 0 | `sheet-writeback.csv`, `writeback-verify.json` (A) |
| 6 | Run log, bug draft | Claude | Thấp | `run-log.md`, `bug-drafts.md` |

## 2. Thư mục run

```
tickets/<KEY>/runs/<YYYY-MM-DD>_<tab-hoặc-scope>/
  plan.md                    ← scope, TC loại trừ + lý do, snapshot Note gốc
  batch-01/
    brief.json               ← Claude viết, agy đọc
    status.json              ← agy cập nhật sau mỗi TC
    results.json             ← agy trả
    evidence/<TC ID>_<n>.png ← agy chụp
    review.json              ← Claude chốt status
  batch-02/ …
  sheet-writeback.csv        ← Claude sinh, agy/user dùng để ghi
  writeback-verify.json      ← agy trả (option A)
  run-log.md
  bug-drafts.md
```
agy chỉ được ghi trong `tickets/*/runs/` (setup §2).

## 3. Bước 1 — Claude: đọc sheet, validate, chia batch
- Pre-flight như execute §3. Đọc **chỉ các cột cần** qua gviz (execute §6.1).
- TC invalid theo §7 → không giao agy, đưa thẳng vào `sheet-writeback.csv` với BLOCKED.
- TC có bước side-effect §9 → hỏi user; unattended thì BLOCKED `Needs confirmation`. Không giao agy.
- Chia batch ≤10 TC: cùng Pre-condition/fixture gom chung, theo sheet order, TC phụ thuộc trước, logout/session cuối.
- Viết `brief.json` theo `templates/agy-brief.md`: chỉ id, precondition, test_data, steps, expected. Không gửi Note cũ, không credential.
- Ghi snapshot Note gốc của các TC trong scope vào `plan.md` (cần để append ở bước 5).
- Model: flash + effort low cho TC UI đơn giản; pro/high cho Human in the Loop, Pin data, expression.

## 4. Bước 2 — agy: chạy TC, chụp evidence
Gọi **`ask-antigravity`** (`cd` = thư mục project, `timeout` ≥ 1.800.000 ms, không `skipPermissions`) với prompt trong `templates/agy-brief.md`. **Không dùng `delegate-antigravity`**: trong bridge này nó là tool sửa code trong git worktree và luôn bật `--dangerously-skip-permissions`. agy phải:
- cập nhật `status.json` sau mỗi TC: `{"done":3,"total":10,"current":"TC_004","state":"running"}` (`state`: running | done | error);
- chụp ≥1 screenshot trạng thái cuối mỗi TC, thêm 1 ảnh tại bước lệch expected (nếu có): `evidence/<TC ID>_<n>.png`;
- ghi `results.json` đúng `templates/agy-results.schema.json` **sau mỗi TC** (ghi lại cả file), để timeout không làm mất kết quả các TC đã chạy;
- chỉ dùng `read_file`, `write_file` và `call_mcp_tool` server `chrome`; **không** `run_command` (headless tự deny → agy dừng, không output).

## 5. Bước 3 — Claude: chờ (rất ít token)
- Qua Cowork, lệnh gọi tới máy user trả về sau 60 s dù agy vẫn đang chạy → **luôn poll**, không gọi lại tool (sẽ chạy trùng). Poll bằng `device_bash` (vòng lặp `sleep`, kiểm tra trường `state`, không grep chuỗi `done`), thưa ≥2 phút, chỉ đọc tóm tắt:
  - `cat batch-NN/status.json`
  - `jq '[.results[].proposed_status] | group_by(.) | map({(.[0]): length}) | add' batch-NN/results.json`
- **Không** đọc toàn bộ `results.json` hay mở evidence ở bước này.
- `status.json`/`results.json` không đổi >15 phút → coi như treo/timeout, xử lý theo §10.

## 6. Bước 4 — Claude: review (chỉ số ít TC)
Lọc bằng `jq` trên máy user, chỉ đưa vào context TC thuộc nhóm cần xem:

| Nhóm | Claude làm |
|---|---|
| PASSED "sạch": `steps_completed` = số step, mọi `expected_points.observed_match` = true, có evidence | Chấp nhận, **không** mở evidence |
| PASSED có quoted text trong Expect Result | So khớp nguyên văn bằng `jq`/`grep` trên `observed`/`error_text`, không mở ảnh |
| PASSED thiếu điều kiện | Xử lý như BLOCKED nghi vấn |
| Spot-check: 1 PASSED ngẫu nhiên mỗi batch | Mở 1 screenshot; nghi ngờ → chạy lại trong Chrome |
| FAILED | Mở evidence tại bước sai. Lệch rõ → FAILED. Không rõ → tái hiện 1 lần trong Chrome |
| BLOCKED | Đọc lý do. Môi trường chập chờn / agy hiểu sai step → giao lại agy batch nhỏ hoặc Claude chạy. Lý do hợp lệ (§7, §9, quyền) → BLOCKED |

- Xem ảnh: `device_stage_files` đúng file cần rồi Read. Không stage cả thư mục evidence.
- Claude viết lại Actual Result theo execute §11 (1–3 câu, cùng ngôn ngữ TC) từ `observed`.
- Ghi `review.json`: `[{"id","final_status","actual_result","note_entry","verified":"auto|evidence|chrome|spot","bug":true|false}]`.
- Note entry: `[EXEC <YYYY-MM-DD> DEV] via agy` (+ `verified by Claude` cho TC đã xem evidence/tái hiện/spot-check).

## 7. Bước 5 — Ghi sheet
Claude sinh **một** `sheet-writeback.csv` cho cả run (từ mọi `review.json` + TC BLOCKED do validate), header theo `templates/sheet-writeback.csv`:
`Test Case ID, Scenario, Actual Result, Status, Note` — Scenario để đối chiếu dòng; Note là **giá trị cuối** = Note gốc + ` | ` + entry mới (Note gốc rỗng thì chỉ entry).
Trước khi xuất, kiểm bằng script: không ô nào bắt đầu bằng `= + - @`, không xuống dòng, Status ∈ {PASSED, FAILED, BLOCKED}, không trùng ID.

**Option A — agy ghi**
- Gọi agy với `templates/agy-sheet-write-brief.md`. agy theo execute §6.3: Name Box, check ID + Scenario trước khi gõ, cảnh giác autocomplete, re-read sau khi ghi.
- agy trả `writeback-verify.json`: `[{"id","row","written","readback_match","error"}]`.
- Claude chỉ kiểm: số dòng = số TC và mọi `readback_match` = true (`jq`). Kiểm chéo bằng 1 query gviz đếm Status theo scope. Dòng lỗi → Claude sửa trong Chrome (§6.3) hoặc chuyển user.
- Điều kiện: browser của agy đã đăng nhập Google có quyền edit sheet. Không có → dùng option B.

**Option B — user ghi**
- Dòng trong scope **liên tục** → Claude sinh `sheet-paste.md`: mỗi cột đích (Actual Result, Status, Note) là một khối giá trị theo thứ tự dòng, kèm ô bắt đầu (vd. `L12`). User chọn ô → paste.
- Dòng **không liên tục** → user mở `sheet-writeback.csv` và ghi tay, hoặc chuyển sang option A.
- User báo xong → Claude kiểm bằng 1 query gviz (ID + Status) so với CSV, báo dòng lệch.

## 8. Bước 6 — Claude: run log, bug draft
- `run-log.md` theo `templates/run-log.md` (có cột Executor = agy/Claude, Verified = auto/evidence/chrome/spot).
- `bug-drafts.md`: mỗi TC FAILED một draft theo execute §12, evidence trỏ tới file trong `evidence/`.
- Tạo Jira chỉ sau khi user confirm, rồi thêm `Bug: <KEY>` vào Note (qua option A/B như trên).
- Cuối run: summary theo execute §13 + danh sách `created_data` gộp từ các `results.json`.

## 9. Không bao giờ giao agy
Jira; bước side-effect §9; credential; sửa định nghĩa TC; ghi sheet ngoài các cột trong `sheet-writeback.csv`; ghi file ngoài `tickets/*/runs/`.

## 10. Khi agy lỗi
- Timeout / status ≠ SUCCESS / `state: error`: thử lại batch 1 lần với ít TC hơn; vẫn lỗi → Claude chạy bằng Chrome theo skill `run-test`, ghi lý do vào run log.
- Soft-deny quyền (stderr có notice, kết quả thiếu bước hoặc thiếu ảnh): dừng giao, báo user bổ sung `settings.json`.
- Timeout giữa chừng: TC có trong `results.json` giữ nguyên; TC thiếu → batch mới chỉ gồm các TC đó.
- Thiếu `antigravity health` OK → chạy hoàn toàn theo skill `run-test`, báo user 1 dòng.
