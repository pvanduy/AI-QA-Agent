---
name: "create-bug-report"
description: "Dùng sau khi run-test chạy xong có TC FAILED, hoặc khi user gõ /create-bug-report, để viết bug report theo mẫu team (title [ENV][Feature], Steps to Reproduce, Expected, Actual, screenshot)."
---

# Create bug report — a2zflow

Viết bug report cho từng TC **FAILED** theo đúng mẫu dưới đây, kèm screenshot. Chỉ tạo issue trên Jira khi user duyệt rõ.

## 1. Khi nào chạy

- **Tự động sau `/run-test`**: run-test xong và có ít nhất 1 TC `FAILED` → chạy skill này cho các TC đó. TC `BLOCKED` không viết bug (đó là vấn đề môi trường/điều kiện, không phải lỗi sản phẩm).
- **Gọi trực tiếp**: `/create-bug-report [TC_ID...]` → dùng run log gần nhất (`tickets/<KEY>/run-log_*.md` hoặc kết quả trong chat). Không có run log → hỏi user mô tả lỗi.
- Không có TC FAILED → báo "Không có bug cần tạo" và dừng.

## 2. Mẫu (bắt buộc giữ đúng cấu trúc, tiếng Anh)

**Title**

```text
[<ENV>][<Feature>] <Short issue summary>
```

- `<ENV>`: `DEV STAGE` cho `dev.a2zflow.ai`; môi trường khác dùng tag user đã nêu cho lần chạy đó (vd. `STAG`). Không đoán — chưa rõ thì hỏi.
- `<Feature>`: tên node/màn hình/tính năng (vd. `Gmail`, `Human in the Loop`, `Overview`), lấy từ tab sheet, Scenario hoặc ticket MART.
- Summary ngắn, mô tả hiện tượng sai (vd. `Incorrect error message when revoking account`), không viết hoa toàn bộ, không dấu chấm cuối.

**Body**

```text
<1–2 câu mô tả: bối cảnh + hành động của user + hệ thống đang làm gì sai>

Steps to Reproduce:

1. <bước>
2. <bước>
3. <bước>


Expected Result: <kết quả đúng>

Actual Result: <kết quả quan sát được>
<screenshot>
```

Ví dụ chuẩn:

```text
Title: [DEV STAGE][Gmail] Incorrect error message when revoking account

When a user revokes access to their connected Gmail account and attempts to test the Gmail node, the system displays a generic "Invalid credentials" error message in the Output tab

Steps to Reproduce:

1. Add a Gmail node to the workflow and successfully connect a Gmail account.
2. Revoke the application's access to the connected account (e.g., via Google Account security settings).
3. Return to the workflow and click Test on the Gmail node.
4. Navigate to the Output tab to view the error details.


Expected Result: The error message should be: Authentication failed. Please reconnect your Gmail account.

Actual Result: The system displays a misleading Invalid credentials error message
<image screen shot>
```

## 3. Lấy nội dung từ TC

| Phần | Nguồn | Quy tắc |
|---|---|---|
| Mô tả | Scenario + Actual Result | Câu "When a user …, the system …". Không suy diễn nguyên nhân. |
| Steps to Reproduce | Pre-condition + Test Steps + Test Data | Viết thành câu hành động, đánh số, mỗi câu kết thúc bằng dấu chấm. Pre-condition thành bước đầu. Ghi **đúng dữ liệu đã dùng** (tên workflow `QA-AUTO-…`, giá trị nhập) để dev tái hiện được. Bước cuối là chỗ nhìn thấy lỗi. |
| Expected Result | Expect Result của sheet | Text trong ngoặc kép ở sheet giữ nguyên từng chữ. Không sửa theo hành vi thực tế. |
| Actual Result | Actual Result đã ghi vào sheet / quan sát | Nêu đúng text lỗi hiển thị. Không log, không stack trace. |
| Screenshot | Chụp lúc TC FAILED | Xem §4. |

Không bao giờ bịa bước, dữ liệu hay kết quả. Thiếu thông tin → hỏi (chạy unattended → ghi `[CẦN LÀM RÕ]` vào chỗ thiếu và báo trong tóm tắt).

## 4. Screenshot

- Trong lúc run-test, khi một TC bị FAILED, chụp ngay màn hình chỗ lỗi bằng Claude in Chrome `computer` action `zoom` vào vùng lỗi (panel/node/Output tab) với `save_to_disk: true`. Mỗi bug **1 ảnh** đúng chỗ Actual Result nói tới; ảnh phụ chỉ khi thật cần.
- Nếu lúc chạy chưa chụp: tái hiện lại đúng các bước rồi chụp. Không tái hiện được → ghi rõ trong bug là chưa có ảnh.
- Không để lộ password, token, email cá nhân không liên quan trong ảnh.
- Lưu ảnh: `/mnt/user-data/outputs/<KEY>_bugs/<TC_ID>.png` → `SendUserFile` → `device_commit_files` về `__PROJECT_DIR__/tickets/<KEY>/bugs/<TC_ID>.png`. Không có MART key → dùng tên tab sheet thay cho `<KEY>`.

## 5. Xuất file

- Mỗi bug một file `tickets/<KEY>/bugs/<TC_ID>_bug.md` (title dòng đầu, body đúng mẫu, dòng screenshot là tên file ảnh `<TC_ID>.png`), ghi trên máy user bằng `device_bash`.
- Gửi trong chat bảng review:

| # | TC ID | Title | Severity | Screenshot | File |
|---|---|---|---|---|---|

  kèm nội dung từng bug (đúng mẫu) để user đọc.

## 6. Tạo trên Jira (chỉ khi user duyệt)

Theo quy tắc Jira trong CLAUDE.md:

1. Hỏi Sprint/Parent: gợi ý Epic `General Bug Sprint <N>` của sprint hiện tại; user xác nhận. Assignee để trống trừ khi user chỉ định.
2. Lập plan (chỉ đọc, có kiểm tra trùng summary):
   `cd $HOME/mnt/__PROJECT_NAME__ && python3 scripts/jira_ops.py create --type Bug --summary "<title>" --description-file tickets/<KEY>/bugs/<TC_ID>_bug.body.txt [--parent <EPIC>] [--sprint <ID>] [--qc me]`
   (`.body.txt` = body không gồm dòng title.) `device_bash` lỗi `403 from proxy` → đưa lệnh cho user chạy trong Terminal Mac, chờ "xong", đọc `jira-out/latest.md`.
3. Gửi bảng review từ plan → chờ user duyệt rõ ("ok", "tạo đi") → `python3 scripts/jira_ops.py apply <plan>`.
4. `jira_ops.py` chưa hỗ trợ đính kèm ảnh: nhắc user kéo `tickets/<KEY>/bugs/<TC_ID>.png` vào issue vừa tạo (chỗ `<screenshot>` trong description).
5. Sau khi có key: append `Bug: <KEY>` vào Note của TC trong sheet (theo §6.3 của run-test) và cập nhật run log.

## 7. Kết thúc

Bảng tổng hợp: TC ID · Title · Jira key + link (hoặc "chưa tạo") · ảnh đã đính kèm hay chưa · việc còn chờ user.