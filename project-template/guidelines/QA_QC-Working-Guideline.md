## **QA/QC Working Guideline**

Mục tiêu: chuẩn hóa cách làm QA/QC để team mở rộng vẫn giữ chất lượng, tốc độ và tính minh bạch.

- Test Case Definition

Danh sách test case chi tiết được quản lý tập trung tại link sau:  [2. Test Case](https://drive.google.com/drive/folders/1MPTdjSpXhmf9HQdA0hlcUEt6XYnMOQum)

- Tiêu chuẩn viết test case

- Mỗi test case phải rõ ràng, có thể chạy lại bởi người khác và cho cùng kết quả.

- Mỗi test case chỉ kiểm tra 1 mục tiêu chính.

- Bước thực hiện phải đo được, tránh từ mơ hồ như “kiểm tra đúng”.

- Kỳ vọng phải cụ thể (UI, API code, DB, log nếu liên quan).

- Test data phải định danh rõ (ID user, role, dữ liệu đầu vào).

- Naming convention

- Định dạng: TC_<Node/Feature>_<Scenario>*<**Expected**>*_ID

- Ví dụ: TC_AUTH_LOGIN_ValidCredential_LoginSuccess_01

- Required sections trong test case

- Test Case ID

- Scenario

- Pre-condition (Optional)

- Test Data (Optional)

- Steps

- Actual Result

- Expected Result

- Severity 

- Type (Positive/Negative/Edge)

- Automation Candidate (Yes/No + lý do)

- Owner

| Test Case ID | Scenario | Pre-condition | Test Data | Steps | Actual Result | Expect Result | Severity | Type | Status | Automation Candidate | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

**Example template**: [Template test case](https://docs.google.com/spreadsheets/d/1BkqARgRfd12jp3lCIFrE_hxptI0eVzawnEENhnb--iM/edit?gid=0#gid=0)

- Coverage rule (Positive/Negative/Edge)

- 100% Acceptance Criteria (AC) phải có test case.

- Mỗi AC tối thiểu 1 Positive + 1 Negative.

- Edge case bắt buộc cho boundary, null/empty, max length, timeout, concurrency, permission.

- Với luồng, phải có đầy đủ happy path + failure path + recovery path.

- Severity

| Định nghĩa | Ví dụ |
| --- | --- |
| Blocker/Critical | Không thể checkout/navigate/crash |
| Major | Sai nghiệp vụ chính |
| Minor | Sai UI không chặn flow |
| Trivial | Lỗi chính tả |

- Cross Review Process

- Checklist review test case

- Có link đúng với requirement/Jira.

- Steps và Expected rõ ràng, tái chạy được.

- Có đủ Positive/Negative/Edge.

- Severity hợp lý.

- Test data rõ và có thể chuẩn bị.

- Có đánh dấu Automation candidate.

- Checklist review automation script

- Test name rõ, phản ánh business flow.

- Có Assert đủ mạnh, không chỉ check “Element Exists”.

- Không Hard-code dữ liệu nhạy cảm.

- Có Retry/Wait hợp lý, tránh Flaky.

- Script độc lập, chạy được trên CI.

- Có Logging/Screenshot khi Fail.

- Có Cleanup data sau test.

- Automation Coverage Commitment

- Mục tiêu coverage

- Mỗi sprint: tự động hóa tối thiểu 20-30% test case mới thuộc các tính năng đã ổn định. 

- Mỗi release: tự động hóa tối thiểu 60% regression suite cho các happy path.

- Tiêu chí chọn automation candidate

- Chạy lặp lại nhiều lần thành công.

- Ổn định, ít thay đổi UI/business rule.

- Rủi ro business cao nếu lỗi.

- Tốn thời gian nếu test tay.

- Dữ liệu có thể tạo/dọn tự động.

- Setup & environment for automation test

**Docs**: [Git Setup & Clone Repository](https://docs.google.com/document/d/1_kGOqMOi_6vlK7__oZiqj9-raCB7PSMr8-OSVRecJh0/edit?tab=t.0#heading=h.jo0x2ufou2df)

- Bug Reporting and Jira Structure Guidelines

[Environment][Feature/Function][Short Issue Summary]

**E.g:** Title: [STAG][Login] Password field accepts invalid characters.

**Description: **Password input field allows users to enter invalid characters without validation or restriction.

- Steps to reproduce

- Actual result:

- Evidence: attachments, screenshots or videos.

- Expected result:

- Sprint/ Parent/ Epic

- Assign to the developer & report by @QA

- Note ( nice to have for explain)

=> Must add data / payload so the dev can reproduce easier.
