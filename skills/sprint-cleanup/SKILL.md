---
name: "sprint-cleanup"
description: "Dùng khi start new sprint (bước 3, sau tạo Epic và task QC) hoặc khi user muốn dọn/xoá file không còn cần trong __PROJECT_NAME__: tickets cũ, log jira-out, .DS_Store."
---

# Dọn file sau khi start new sprint

Project: `__PROJECT_DIR__` (trong `device_bash`: `$HOME/mnt/__PROJECT_NAME__`).
Script: `scripts/sprint_cleanup.py` (stdlib, 2 lệnh `plan` và `apply --confirm`).

## Xoá gì / giữ gì

| Sẽ xoá | Quy tắc |
|---|---|
| `tickets/<KEY>/` | KEY **không** nằm trong danh sách ticket của sprint mới → xoá cả thư mục (CSV, run log, evidence) |
| `jira-out/*` | Mọi file trừ `latest.md` (log check/read/search, plan_*.json) |
| `.DS_Store` | Mọi nơi |

Không bao giờ đụng: `scripts/ skills/ guidelines/ templates/ setup/ 00-index/ claude/ CLAUDE.md jira_config.json`.
Xoá là **vĩnh viễn** (không vào Thùng rác). Test case vẫn còn bản trên Google Sheet (link trong `sheet-link.md`).

## Quy trình

1. **Lấy danh sách ticket cần giữ** = ticket gốc của sprint mới (danh sách user dán ở bước 2 của "start new sprint"). Chưa có → hỏi user dán ID; user muốn có thể đọc từ Jira bằng `python3 scripts/jira_ops.py search "project = MART AND sprint = <id>"`. Không có danh sách → không chạy (nếu không sẽ xoá hết tickets/).
2. **Lập kế hoạch (không xoá):**
   ```
   cd $HOME/mnt/__PROJECT_NAME__ && python3 scripts/sprint_cleanup.py plan --keep MART-xxxx MART-yyyy --sprint N
   ```
3. **Gửi bảng review** đúng như script in ra (mục, lý do, số file, dung lượng, ngày sửa). Thêm 1 dòng nhắc: xoá vĩnh viễn; ticket nào cần giữ thêm thì nói để chạy lại `plan` với `--keep` bổ sung.
4. **Chờ user duyệt rõ** ("ok", "xoá đi", "duyệt"). Không duyệt / im lặng → không xoá.
5. **Xoá:**
   - Lần đầu trong session, `device_bash` chưa có quyền xoá → gọi `device_request_delete_permission` với folder `__PROJECT_DIR__`, reason nêu số mục sẽ xoá.
   - Rồi chạy `python3 scripts/sprint_cleanup.py apply --confirm` (chỉ xoá đúng các mục trong `.sprint-cleanup-plan.json` vừa review).
   - User từ chối quyền xoá → đưa lệnh cho user tự chạy trong Terminal Mac: `cd __PROJECT_DIR__ && python3 scripts/sprint_cleanup.py apply --confirm`, chờ báo "xong".
6. **Gửi bảng kết quả** script in ra. Có dòng LỖI → báo user, chạy lại `apply --confirm` là an toàn.

## Lưu ý

- Không tự thêm quy tắc xoá ngoài bảng trên; muốn xoá thêm loại file khác → hỏi user, sửa script, không xoá tay.
- Không xoá thư mục ticket đang chạy dở (user nhắc) dù không thuộc sprint mới — thêm KEY đó vào `--keep`.
- Khi chạy trong "start new sprint": đưa phần file đã dọn vào bảng báo cáo tổng hợp cuối quy trình.