---
name: "verify-bug-jira"
description: "Use when asked to verify/retest/validate a Jira bug (link or key like MART-3190, status READY FOR TESTING) on a2zflow: read ticket, retest in Chrome, capture evidence, draft the Jira comment."
---

# Verify (retest) Jira bug trên a2zflow

Mục tiêu: đọc bug → retest trên môi trường → chụp evidence → viết comment Jira theo mẫu team (ACCEPT PASSED / REOPEN). Không tự ghi vào Jira.

## 1. Đọc ticket
Đọc bằng `scripts/jira_reader.py` trong project __PROJECT_NAME__, theo skill `jira-links-via-mcp`. Không dùng Atlassian MCP (bị chặn IP); không mở Chrome để đọc Jira.
1. Đã có `jira/<KEY>.md` mới thì đọc luôn: `cd $HOME/mnt/__PROJECT_NAME__ && cat jira/<KEY>.md`.
2. Chưa có: thử chạy trong `device_bash`:
   `cd $HOME/mnt/__PROJECT_NAME__ && env -u JIRA_BASE_URL -u JIRA_EMAIL -u JIRA_API_TOKEN python3 scripts/jira_reader.py <KEY> --config ~/Projects/CLAUDE/jira_config.json -o jira`
   - Nếu `Tunnel connection failed: 403` / `403 from proxy` (egress chặn atlassian.net): đưa người dùng lệnh chạy trong Terminal Mac rồi chờ "xong":
     ```bash
     cd __PROJECT_DIR__ && unset JIRA_BASE_URL JIRA_EMAIL JIRA_API_TOKEN && python3 scripts/jira_reader.py <KEY> --config ~/Projects/CLAUDE/jira_config.json -o jira
     ```
   - Cần xem ảnh hoặc video trong bug thì thêm `--download-attachments`, sau đó `device_stage_files` rồi Read.
   - Config ở `~/Projects/CLAUDE/jira_config.json`. Chỉ kiểm tra độ dài/prefix token (~192, `ATATT`), KHÔNG in token.
3. Đọc `jira/<KEY>.md` (description, AC, comment, attachment, issuelinks, parent).

## 2. Phân tích bug trước khi test
Rút ra: môi trường (tag trong title, vd `[DEV STAGE]`), màn hình/feature, Steps to Reproduce, Expected (text trong backtick/quote phải khớp chính xác), Actual cũ, và **comments** (thường chứa làm rõ requirement, vd "500 ký tự gồm khoảng trắng", phạm vi FE/BE).
Lập checklist retest:
- Case chính đúng steps của ticket.
- Boundary: giới hạn (N), N+1, quay lại N (lỗi phải biến mất).
- Biến thể nhập: gõ phím thật vs paste; text có dấu tiếng Việt/khoảng trắng.
- Input bị cắt/clamp im lặng thay vì hiện message → FAILED.
- Phần không kiểm được trên UI (BE/API, DB, email) → ghi rõ "not covered", không tính PASSED.
Nếu chưa rõ người dùng muốn retest hay chỉ viết TC → hỏi bằng AskUserQuestion.

## 3. Retest trong Chrome (Claude in Chrome)
- Load tool Chrome một lần (tabs_context_mcp, navigate, computer, find, javascript_tool, get_page_text). Tạo tab mới.
- Mặc định `https://dev.a2zflow.ai/en/overview`; môi trường khác chỉ khi người dùng nêu. Không bao giờ production.
- Gặp trang Sign In: KHÔNG tự bấm đăng nhập (kể cả khi Chrome autofill). Nhờ người dùng đăng nhập rồi chờ "ok".
- a2zflow builder:
  - Action node bị disable khi chưa có trigger → thêm Human Input › Web Form trước (tìm "Form"), rồi bấm `+` ở handle để thêm node cần test (vd tìm "Extract" → AI › Extract Structured Data).
  - Field là CodeMirror: click vào field, kiểm tra `document.activeElement.classList.contains('cm-content')`, rồi `document.execCommand('selectAll'); document.execCommand('insertText', false, text)`. Tạo chuỗi đúng độ dài bằng repeat (vd `'ab c '.repeat(100)` = 500).
  - Thêm 1 ký tự bằng phím thật (`cmd+End` rồi type) để test sự kiện gõ.
  - Kiểm tra bằng JS: độ dài nội dung editor và `document.body.innerText.match(/<expected message>/)`.
- Không Publish, không Run workflow gửi ra ngoài, không đổi setting workspace. Ghi lại mọi node/data đã tạo.

### 3a. Field required + giá trị/expression rỗng lúc runtime (vd MART-3171)
Dùng lại workflow fixture có sẵn trên DEV, KHÔNG tạo mới và KHÔNG xoá:
- **QA-MART-3171-retest** — `https://dev.a2zflow.ai/en/workflow/d88503ab-3ed8-456e-b441-9708a8e67e19`
- Cấu trúc: `Schedule Trigger` → `CSV › Convert CSV to JSON` (CSV Text = `1,2` / `2,` → cột `2` của dòng đầu rỗng) → node cần test (hiện là `AI › Summarize Text`).
- Prompt/field cần test = variable block `data[0]['2']` (chèn bằng nút `+` của field, không gõ tay `{{ }}` vì sẽ thành text thường) + `""` → evaluate ra chuỗi rỗng.
- Đổi Action của node AI (Summarize / Chat / Classify / Extract…) hoặc thay node khác vào cuối nếu ticket khác node; giữ nguyên Schedule Trigger + CSV.
- Chạy: bấm **Run Test** trên toolbar (không cần submit form). Kiểm tra cả Logs › node › OUTPUT và tab **Test › Output** của node đều hiện message expected (vd `Prompt field is required`).
- Ngoài case runtime, vẫn test thêm trên tab Configure: xoá trống và chỉ nhập khoảng trắng → phải hiện lỗi required (vd `Prompt is required.`) và không vào được tab Test.
- Sau khi test, trả field về `data[0]['2']""` để lần sau dùng lại được.

## 4. Evidence
- Với mỗi case, chụp `computer` action `zoom` vào vùng panel + node (giữ cùng region và scale cho đồng bộ) với `save_to_disk: true`.
- Mặc định **mỗi case 1 ảnh** — ảnh chụp đúng chỗ Expected của ticket nói tới. Ảnh phụ chỉ thêm khi thật cần và phải nói rõ thuộc case nào; bảng tóm tắt luôn 1 dòng = 1 case.
- Copy vào `/mnt/user-data/outputs/<KEY>_evidence/` với tên rõ nghĩa: `01_<case>.png`, `02_<case>.png`…; `SendUserFile` rồi `device_commit_files` về `__HOME__/Projects/CLAUDE/jira/<KEY>_evidence/`.
- Báo người dùng đường dẫn folder và mapping case → file.
- **Hiển thị ảnh trong chat để copy**: luôn gọi `SendUserFile` với TẤT CẢ ảnh evidence trong một lần gọi, `display: "render"`, `status: "normal"`, `caption` ghi mapping ngắn (vd `01 = tooltip File; 02 = panel Select Input Source`). Ghi file bằng `cp` không tự hiện trong chat, nên bước này bắt buộc — người dùng cần thấy ảnh ngay để copy/kéo vào cột Evidence của Jira mà không phải mở folder.

## 5. Kết luận
- PASSED: mọi điểm Expected quan sát được trên UI.
- FAILED (REOPEN): ít nhất một điểm khác (sai text, không hiện lỗi, bị cắt im lặng, lỗi không mất khi về N).
- BLOCKED: không vào được tính năng (env down, thiếu quyền) — không gọi là FAILED.

## 6. Comment Jira (người dùng tự dán)
Viết bằng tiếng Anh. Quy tắc BẮT BUỘC:
- Cột **Steps**: mỗi bước có số thứ tự dạng `Step 1:`, `Step 2:`, `Step 3:`… và **mỗi step nằm trên một dòng riêng (xuống dòng thật)**. Step cuối luôn là `Verify that ...` với text expected giữ nguyên trong `backtick`. Không dùng gạch đầu dòng `-`, không để `<br>` hiện dạng chữ.
- Dòng cuối cùng của comment luôn là `Thanks,`.

Vì bảng markdown không chứa được xuống dòng thật, xuất comment thành file HTML `<KEY>_comment.html` trong folder evidence (bảng HTML, các step cách nhau bằng `<br>` nên hiển thị thành xuống dòng thật), ghi bằng `Write` vào `/mnt/user-data/outputs/<KEY>_evidence/` rồi `device_commit_files` về `__HOME__/Projects/CLAUDE/jira/<KEY>_evidence/`. Hướng dẫn người dùng: mở file trong trình duyệt → `Cmd+A`, `Cmd+C` → dán vào ô comment Jira (giữ nguyên bảng và xuống dòng). Trong chat có thể hiển thị bản xem trước dạng text.

Mẫu nội dung:

```
Hi all,

ACCEPT PASSED on <DD/MM/YYYY>

| Case | Steps | Evidence |
| <case name> | Step 1: <step>
               Step 2: <step>
               Step 3: Verify that <expected trong `backtick`> | [Screenshot – <case>] |

Env: DEV (dev.a2zflow.ai)
Note: <phần chưa cover, vd BE validation>

Thanks,
```
- Nếu FAILED: thay status bằng `REOPEN`, thêm cột/dòng Actual cho case fail.
- Nhắc người dùng: lozenge xanh tạo bằng `/status` trong Jira; kéo ảnh từ folder evidence vào cột Evidence; @mention phải gõ lại trong Jira.
- Chỉ dùng `addCommentToJiraIssue` / `transitionJiraIssue` khi người dùng yêu cầu rõ và MCP hoạt động.

## 7. Kết thúc
Tóm tắt ngắn: kết quả từng case (bảng, 1 dòng = 1 case), điểm chưa cover, dữ liệu test đã tạo trên env và hỏi có cần xoá không (trừ workflow fixture ở 3a — luôn giữ).
Trước khi gửi tóm tắt, kiểm tra ảnh evidence đã được hiển thị trong chat (bước `SendUserFile` ở mục 4); chưa thì gửi ngay.