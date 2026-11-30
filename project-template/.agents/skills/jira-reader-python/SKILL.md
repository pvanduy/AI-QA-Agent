---
name: jira-reader-python
description: Use whenever a Jira ticket must be read (Jira link, issue key like MART-3129, JQL): use the jira_reader.py script in ~/Projects/CLAUDE on the user's Mac instead of the Atlassian MCP connector or a browser.
---

> **Đã gộp vào `skills/jira-links-via-mcp.md`** (16/11/2026). Dùng bản đó: chạy `scripts/jira_reader.py` trong project với `--config ~/Projects/CLAUDE/jira_config.json -o jira`. File này giữ lại để tham khảo.

# Đọc Jira ticket bằng jira_reader.py (~/Projects/CLAUDE)

## Khi nào dùng
- **Mặc định cho mọi lần cần đọc Jira ticket**: link Jira (`https://ossworks.atlassian.net/browse/KEY-123`, link board có `selectedIssue=KEY-123`), mã issue (regex `[A-Z][A-Z0-9]+-\d+`), hoặc tìm theo JQL (sub-task, linked issues, epic con).
- KHÔNG dùng Atlassian MCP (`mcp__Atlassian__*`, bị chặn do IP allowlist) và KHÔNG mở Chrome/browser/WebFetch/curl cho link Atlassian, trừ khi người dùng yêu cầu rõ.

## Setup có sẵn trên máy người dùng (Mac)
- Folder: `__HOME__/Projects/CLAUDE` (trong device_bash: `$HOME/mnt/Projects/CLAUDE` hoặc `$HOME/mnt/CLAUDE` tuỳ folder nào được connect).
- `jira_reader.py`: script đọc Jira (Python stdlib). Bản gốc trong project A2Z: `scripts/jira_reader.py`.
- `jira_config.json`: `{"base_url": "https://ossworks.atlassian.net", "email": "<email Jira của bạn>", "api_token": "..."}` — người dùng tự quản lý token.
- Kết quả: `jira/<KEY>.md` (hoặc `.json`).

## Các bước
1. Lấy issue key từ link/tin nhắn.
2. Kiểm tra folder đã connect: `get_device_info` → `connectedFolders` có `__HOME__/Projects` hoặc `__HOME__/Projects/CLAUDE`. Nếu chưa, gọi `device_request_folder_access` với `~/Projects/CLAUDE` (một lần; nếu bị từ chối, nhờ người dùng bấm "Add folder" chọn folder đó).
3. Nếu đã có `jira/<KEY>.md` (thường là do người dùng vừa chạy trên Terminal) → đọc bằng device_bash (`cat`).
4. Thử chạy trực tiếp trong device_bash:
   `cd <folder> && env -u JIRA_BASE_URL -u JIRA_EMAIL -u JIRA_API_TOKEN python3 jira_reader.py <KEY> -o jira`
   Thành công → `cat jira/<KEY>.md` và dùng nội dung.
5. Nếu lỗi `cannot reach ... Tunnel connection failed: 403` (egress của Cowork chặn `*.atlassian.net`): KHÔNG thử lại nhiều lần. Đưa người dùng lệnh chạy trên Terminal của Mac rồi chờ họ nhắn "xong":
   ```bash
   cd ~/Projects/CLAUDE
   unset JIRA_BASE_URL JIRA_EMAIL JIRA_API_TOKEN
   python3 jira_reader.py <KEY> -o jira
   ```
   Sau đó đọc `jira/<KEY>.md` bằng device_bash. (Lâu dài: nhờ admin thêm `*.atlassian.net` vào allowlist ở Admin settings → Capabilities, rồi mở task mới.)
6. Dùng nội dung cho tác vụ tiếp theo: review requirement, map AC ↔ test case, define TCs, generate test script.
7. **Xoá file sau khi dùng xong**: khi đã đọc xong nội dung (đã nằm trong context), xoá `jira/<KEY>.md` (và `jira/<KEY>.json`, `jira/<KEY>_attachments/` nếu có) bằng device_bash: `rm -rf jira/<KEY>.md jira/<KEY>.json jira/<KEY>_attachments`.
   - Nếu `rm` báo "Operation not permitted": gọi `device_request_delete_permission` một lần với folder gốc đã connect (vd `__HOME__/Projects` hoặc `__HOME__/Projects/CLAUDE`), reason "Xoá jira/<KEY>.md sau khi đọc xong", rồi xoá lại.
   - Nếu bị từ chối: `mv` file vào `jira/_to_delete/` và báo người dùng tự xoá.
   - Chỉ xoá file trong `jira/` của ticket vừa đọc; KHÔNG xoá `jira_reader.py` hay `jira_config.json`.
   - Báo ngắn cho người dùng là file đã được xoá.

## Lệnh hữu ích
- `python3 jira_reader.py --check` — kiểm tra đăng nhập
- `python3 jira_reader.py KEY1 KEY2 -o jira` — nhiều ticket
- `python3 jira_reader.py --jql "parent = MART-3100" --max 50` — tìm theo JQL
- `python3 jira_reader.py KEY --download-attachments -o jira` — tải attachment (ảnh/PDF cần xem thì `device_stage_files` rồi Read)
- `python3 jira_reader.py KEY --format json -o jira` — dữ liệu thô, custom field

## Xử lý lỗi
- `401`: email/token sai. Nguyên nhân hay gặp: biến `JIRA_*` còn trong Terminal ghi đè file config (→ `unset`), token copy thiếu (token Atlassian hợp lệ dài ~192 ký tự, bắt đầu `ATATT`), email không phải email đăng nhập Jira. Kiểm tra config bằng python chỉ in độ dài/prefix token — KHÔNG BAO GIỜ in token ra.
- `403`: không có quyền xem issue / IP chưa allowlist → người dùng bật VPN công ty.
- `404`: sai key hoặc không có quyền.
- Script mất: đọc `scripts/jira_reader.py` từ project (Projects `project_read`), ghi vào `/mnt/user-data/outputs/jira_reader.py`, rồi `device_commit_files` về `__HOME__/Projects/CLAUDE/jira_reader.py`.

## Bảo mật
- Không yêu cầu người dùng dán token vào chat. Nếu họ đã dán, cập nhật file giúp họ nhưng nhắc revoke token đó và tạo token mới.
- Không in, không log, không commit `jira_config.json` đi đâu khác.
