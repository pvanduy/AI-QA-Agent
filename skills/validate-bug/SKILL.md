---
name: "validate-bug"
description: "Dùng khi user gõ /validate-bug MART-xxxx [...] để retest/verify một hoặc nhiều bug Jira trên a2zflow."
---

# /validate-bug

Cú pháp: `/validate-bug MART-xxxx [MART-yyyy ...]`

Đây là lệnh tắt của skill `verify-bug-jira`. Với từng key trong danh sách, làm đúng toàn bộ quy trình của skill `verify-bug-jira` (đọc ticket, retest, chụp bằng chứng, soạn comment Jira). Không tự post comment lên Jira khi user chưa duyệt.

## Model (tiết kiệm token)

- **1 key:** phiên chính tự làm, không tạo subagent.
- **≥ 2 key:** phiên chính đọc ticket cho tất cả key trước (theo `verify-bug-jira` §1). Phần retest + evidence mỗi key giao 1 subagent `Agent` với `model: "sonnet"`, chạy lần lượt (dùng chung Chrome). Brief tự đủ: key, môi trường, Steps to Reproduce, Expected, comment làm rõ, checklist retest (§2), đường dẫn lưu ảnh; dặn làm theo `verify-bug-jira` §3–§5, không ghi Jira, không hỏi user. Trả về gọn: `{key, result: Fixed|Not fixed|Blocked, observed, evidence_paths}`.
- Phiên chính soạn comment Jira (§6) và bảng tổng hợp.

Nhiều key → xử lý lần lượt, cuối cùng gửi một bảng tổng hợp: key, kết quả (Fixed / Not fixed / Blocked), link bằng chứng, comment đã soạn.