# Start new sprint — chi tiết

Tách từ `CLAUDE.md`. Đọc file này khi user nói "start new sprint" / "sprint mới" / "new sprint" / "bắt đầu sprint" / "kickoff sprint".

Chạy lần lượt 3 skill dưới đây. Mỗi bước kết thúc bằng bảng để user review; chờ user duyệt rồi mới sang bước tiếp.

### Bước 1 — Skill `sprint-epics-via-antigravity`

1. Xác định sprint N: user nêu số thì dùng số đó. Không nêu → hỏi user chọn giữa sprint đang active và sprint future gần nhất (đọc danh sách sprint từ board 2929).
2. Kiểm tra 2 Epic đã tồn tại chưa, rồi chỉ tạo Epic còn thiếu:
   - `General Bug Sprint <N>`
   - `Automate Testcases Sprint <N>`
3. Sprint field của Epic = sprint N, description để trống.
4. Làm đúng theo skill: bảng review (có cột kết quả kiểm tra tồn tại) → user duyệt → tạo → bảng kết quả.

### Bước 2 — Skill `jira-via-antigravity` (task QC)

1. Hỏi user dán danh sách ticket ID (hoặc link Jira) của sprint cần tạo task QC. Chưa có ID → dừng sau bước 1 và nhắc user dán ID khi sẵn sàng.
2. Với mỗi ticket gốc, tạo 2 task là **child work item** (parent = ticket gốc):
   - `[QC] <title ticket gốc> - Create TCs`
   - `[QC] <title ticket gốc> - Execute TCs`
3. Assignee và field QC = __QC_NAME__ (tài khoản Jira trong `jira_config.json`); Sprint theo ticket gốc (ticket gốc không có sprint → hỏi user); description để trống.
4. Làm đúng theo skill: bảng review → user duyệt → tạo → xác minh.

### Bước 3 — Skill `sprint-cleanup` (dọn file không còn cần)

1. Sau bước 2 (đã có danh sách ticket của sprint mới), chạy `python3 scripts/sprint_cleanup.py plan --keep <các KEY sprint mới> --sprint <N>` — chỉ liệt kê, không xoá.
2. Gửi bảng review (mục sẽ xoá, lý do, số file, dung lượng). Nhắc: xoá là **vĩnh viễn**.
3. User duyệt rõ ("ok", "xoá đi") → `python3 scripts/sprint_cleanup.py apply --confirm` → bảng kết quả. Không duyệt thì không xoá.
4. Bước 2 bị bỏ qua (chưa có ID ticket) → hỏi user danh sách ticket cần giữ; chưa có → bỏ qua bước 3.

### Cuối quy trình

Gửi **một bảng báo cáo tổng hợp**: Epic và task đã tạo (key + link), đã có (bỏ qua), lỗi, file đã dọn, và việc còn chờ user.
