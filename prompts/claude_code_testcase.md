Generate test case cho Jira issue {ISSUE_KEY} — KHÔNG gọi OpenAI/Anthropic API (không có API key), Claude Code tự viết test case trực tiếp.

Các bước:
0. Xác định issue key:
   - Nếu {ISSUE_KEY} chưa được thay (còn nguyên placeholder) → lấy giá trị ISSUE_KEYS trong .env (chỉ đọc đúng dòng này: `grep '^ISSUE_KEYS' .env`, KHÔNG in toàn bộ .env vì có secret).
   - Có thể nhiều key, cách nhau dấu phẩy → xử lý lần lượt, mỗi key 1 file CSV riêng.
1. Lấy story từ Jira bằng JiraClient có sẵn trong project (creds trong .env), lưu JSON vào scratchpad rồi đọc file:
   .venv/bin/python -c "from dotenv import load_dotenv; load_dotenv(); from services import JiraClient; import json; print(json.dumps(JiraClient().get_issue('{ISSUE_KEY}'), ensure_ascii=False, indent=2))" > <scratchpad>/{ISSUE_KEY}.json
2. BẮT BUỘC đọc lại prompts/testcase.txt ở MỖI lần chạy, trước khi phân tích requirement (chạy `cat prompts/testcase.txt`, không dựa vào trí nhớ hay tóm tắt bên dưới — file có thể đã được cập nhật). Không đọc được file → dừng lại và báo, không tự viết test case.
   - Thay {requirement} trong testcase.txt bằng summary + description của story vừa lấy ở bước 1.
   - Thực hiện đủ Step 1 → Step 3 của testcase.txt: Step 1 (Clarify) và Step 2 (Scenarios) làm nội bộ để ra danh sách [CẦN LÀM RÕ] và scenario; Step 3 là nội dung CSV.
   - Tuân thủ TOÀN BỘ "Quy tắc coverage bắt buộc" và "Output bắt buộc" trong testcase.txt (vai trò Senior QA, 14 cột CSV đúng thứ tự, Owner = John, Actual Result = N/A, Status = N/A...).
   - Ngoại lệ so với testcase.txt (prompt này được ưu tiên): Requirement ID theo bước 4 (AC.x.y); CSV ghi ra file theo bước 5–6 thay vì chỉ trả về khối CSV; được báo cáo theo bước 8.
   - Viết nội dung test case bằng tiếng Việt, giữ nguyên text UI/message tiếng Anh trong dấu "".
3. Khi phân tích requirement:
   - Bỏ qua nội dung bị gạch ngang (dạng -text- trong Jira markup, kể cả cả dòng bảng/EC bị gạch) — đó là phần đã bị loại bỏ.
   - Nội dung tô màu ({color:#ff991f}, {color:#e06c00} hoặc mã màu cam khác) là giá trị mới thay thế — ưu tiên dùng.
   - Bỏ qua field/tính năng ghi "out of scope" (kể cả out of scope theo Sprint); nếu cần, tạo 1 case xác nhận field/tính năng đó KHÔNG xuất hiện và ghi lý do ở Note.
   - Map mỗi EC (Edge Case) còn hiệu lực và mỗi dòng trong Error Handler Table thành ít nhất 1 test case; ghi mã EC (VD "EC.1-8") hoặc "Error Handler Table: <message>" vào cột Note.
   - Có boundary test (đúng giới hạn và vượt giới hạn 1 đơn vị) cho mọi rule độ dài/khoảng giá trị/thời gian (kể cả giới hạn dưới, số thập phân, deadline Timeout).
   - Kiểm tra trường hợp Expression resolve ra giá trị vượt giới hạn ở Runtime.
   - Điểm mâu thuẫn/thiếu thông tin (VD: message lỗi không có trong Error Table, AC bị nhảy số, In Scope nhưng không có AC, field Type không khớp mô tả): vẫn tạo test case, ghi "[CẦN LÀM RÕ] <câu hỏi cụ thể>" ở cột Note.
4. Requirement ID dùng dạng AC.x.y khớp số AC trong PRD (AC-1.2 → AC.1.2); case không thuộc AC nào (Happy Path chung, Constraint, Scope) để " ".
   Type dùng một trong: Functional, Negative, Boundary, Edge cases, Error Handling, Permission, Integration, UI/UX.
5. Viết CSV bằng một script Python đặt trong scratchpad (không để trong repo), dùng csv.writer(quoting=csv.QUOTE_ALL) để escape đúng; Test Steps khai báo dạng list rồi nối bằng newline thật ("Step1. ...\nStep2. ..."); Test Case ID đánh tự động TC_001, TC_002...
6. Lưu vào outputs/testcases/{ISSUE_KEY}.csv (tạo thư mục nếu chưa có; nếu file đã tồn tại → hỏi trước khi ghi đè).
7. Validate sau khi ghi (đọc lại bằng csv.reader):
   - Header và mọi dòng đủ 14 cột.
   - Không có chuỗi "\n" dạng chữ trong file.
   - Test Steps có từ 2 step trở lên phải chứa newline thật.
   - Requirement ID chỉ có dạng AC.x.y hoặc " ".
   - Mọi EC còn hiệu lực trong PRD đều xuất hiện ở cột Note.
   - Đếm số test case theo Type và số dòng có [CẦN LÀM RÕ].
8. Báo cáo: đường dẫn file, tổng số test case, bảng thống kê theo Type, tóm tắt phần đã bỏ qua (gạch ngang/out of scope) và phần giá trị mới đã áp dụng, danh sách các điểm [CẦN LÀM RÕ] chính (gom nhóm, đánh số) để hỏi PO.
