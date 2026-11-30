---
name: generate-testcase
description: Dùng khi người dùng yêu cầu generate/tạo test case (hoặc lệnh /generate-testcase) từ Jira ticket (MART-xxx), link Jira/Confluence, hoặc requirement dán vào.
---

# Generate Testcases Skill

Tạo test case tự động từ yêu cầu, lưu ra CSV và tạo Google Sheet trong Drive folder `QA Testcases`.

## Quy trình thực hiện:
1. **Lấy Requirement**:
   - Nếu đưa ticket key (vd: `MART-xxx`): Đọc ticket bằng `scripts/jira_reader.py` (theo skill `jira-links-via-mcp`).
   - Nếu dán requirement trực tiếp: Sử dụng nội dung đó.
2. **Sinh Testcases**:
   - Áp dụng cấu trúc prompt tại [testcase-generation-prompt.txt](file://__PROJECT_DIR__/guidelines/testcase-generation-prompt.txt).
   - Xuất dữ liệu ra file: `tickets/<KEY>/testcases_<YYYY-MM-DD>.csv`.
3. **Kiểm tra tính hợp lệ**:
   - Chạy script kiểm tra: `python3 scripts/validate_testcases_csv.py tickets/<KEY>/testcases_<YYYY-MM-DD>.csv`.
4. **Tạo Google Sheet**:
   - Đưa file lên Google Sheet trong thư mục Drive `QA Testcases` và lưu link tại `tickets/<KEY>/sheet-link.md`.
