# AI-QA-Agent — bộ skill QA cho Claude & Antigravity

Bộ skill + script để Claude (Cowork / Claude Code) — và Antigravity (`agy`) — làm QA trên **a2zflow**, Jira `ossworks.atlassian.net`, project **MART**: sinh test case, chạy test case từ Google Sheet, viết bug, retest bug, tạo ticket, khởi động sprint.

## Lệnh nhanh

| Lệnh | Skill | Làm gì |
|---|---|---|
| `/generate-testcase <MART-xxx \| link \| requirement> [--openai]` | `generate-testcase` | Sinh test case → CSV 14 cột đã validate → Google Sheet (folder `QA Testcases`). `--openai`: để OpenAI viết |
| `/run-test <sheet URL> [MART-xxx] [TC_001-TC_020 \| all \| failed]` | `run-test` | Chạy TC trên a2zflow (Chrome, hoặc giao cho agy), ghi kết quả về sheet |
| `/create-bug-report [TC_ID…]` | `create-bug-report` | Viết bug theo mẫu team cho TC FAILED, tạo Jira sau khi duyệt |
| `/validate-bug MART-3190 [MART-3191…]` | `verify-bug-jira` | Retest bug, chụp evidence, soạn comment Jira (ACCEPT PASSED / REOPEN) |
| `/create-ticket qc MART-… \| epic N \| bug … \| task …` | `create-ticket` | Tạo task QC / 2 Epic sprint / bug / task — luôn qua bảng review |
| "start new sprint" | `start-new-sprint` | 2 Epic → task QC → dọn file (`sprint-cleanup`) → báo cáo |
| Dán link Jira / `MART-xxxx` | `read-jira` | Đọc ticket bằng `jira_reader.py` (không dùng trình duyệt) |

Luồng gợi ý: `/generate-testcase MART-xxx` → link sheet → `/run-test <link> all` → `/create-bug-report` → khi dev fix: `/validate-bug`.

Nguyên tắc chung: mọi thao tác ghi Jira / xoá file đều **lập kế hoạch → bảng review → chờ bạn duyệt** rồi mới làm. Không bao giờ chạy trên production.

## Cấu trúc repo

```
skills/                   NGUỒN DUY NHẤT của 8 skill (Claude + Antigravity)
  run-test/references/    tài liệu run-test chỉ mở khi cần (sheet I/O, báo cáo, ghi chú a2zflow, giao cho agy)
project-template/         khung thư mục project QA (folder add vào Cowork)
  CLAUDE.md               quy tắc chung: lệnh, cách chạy script, quy tắc Jira, quy ước
  GEMINI.md               phần riêng cho agy (trỏ về CLAUDE.md)
  guidelines/             chuẩn QA + prompt sinh test case
  scripts/                jira_reader.py, jira_ops.py, validate_testcases_csv.py,
                          gen_testcases_openai.py, sprint_cleanup.py (chỉ stdlib, không cần pip)
  templates/ setup/       brief/schema cho agy, mẫu run log; hướng dẫn cài agy
install.sh                cài / cập nhật cho từng người
tools/
  check.py                kiểm tra repo (link skill, placeholder, token lộ…) — chạy trước khi commit
  export_from_project.py  maintainer: đưa thay đổi file project về project-template/
  obsolete.txt            file / skill đã bỏ (install.sh dọn giúp)
tests/                    test cho script + installer (python3 -m unittest discover -s tests)
```

`install.sh` sinh ra từ `skills/`: `dist/*.zip` (upload vào Claude), `<project>/.agents/skills/` (cho agy) và tuỳ chọn `~/.claude/skills/` (Claude Code). Không sửa skill trong project — sửa ở `skills/` của repo.

Skill và tài liệu cho AI viết bằng **tiếng Anh** để tiết kiệm token; Claude vẫn trả lời bằng tiếng Việt, còn test case / bug / comment Jira bằng tiếng Anh. File dùng placeholder (`__PROJECT_DIR__`, `__QC_NAME__`…) — `install.sh` điền cho từng người. **Không commit token, `.env`, `tickets/`, `jira-out/`.**

## 1. Cần có trước

- macOS, **Claude Desktop** (gói có Cowork), `python3` (thiếu thì `xcode-select --install`), `git`.
- Tài khoản Jira `ossworks.atlassian.net` có quyền tạo issue trong MART.
- Chrome + extension Claude in Chrome (cho `run-test`, `validate-bug`).
- Tuỳ chọn: Antigravity CLI (`agy`) — `project-template/setup/antigravity-setup.md`; OpenAI API key (cho `--openai`).

## 2. Cài lần đầu

```bash
git clone https://github.com/pvanduy/AI-QA-Agent.git ~/Projects/qa-agents-team
cd ~/Projects/qa-agents-team
bash install.sh
```

Script hỏi tên và thư mục project (mặc định `~/Projects/qa-agents-project`), rồi:

1. Tạo thư mục project từ `project-template/` + `.agents/skills/`, điền tên và đường dẫn của bạn.
2. Tạo `~/Projects/CLAUDE/jira_config.json` rỗng (quyền 600). Có token rồi thì chạy `jira_ops.py check` luôn.
3. Đóng gói skill vào `dist/*.zip`.

Tuỳ chọn: `--name "Tên"`, `--project-dir ~/path`, `--claude-code` (cài thêm vào `~/.claude/skills`), `--no-open`, `-y`. Xem `bash install.sh --help`.

## 3. Các bước làm tay

1. **Jira API token:** tạo tại https://id.atlassian.com/manage-profile/security/api-tokens → điền `email` + `api_token` vào `~/Projects/CLAUDE/jira_config.json`. Không gửi token cho ai, không dán vào chat.
2. **Kiểm tra:** `cd <thư mục project> && python3 scripts/jira_ops.py check` → thấy `OK — … user: <tên bạn>`.
3. **Upload skill:** Claude → Settings → Capabilities → Skills → *Upload skill* → lần lượt các file trong `dist/`.
4. **Connector:** Settings → Connectors → Google Drive (cho `/generate-testcase`).
5. **Cowork:** tạo task mới *liên kết với máy này* → Add folder: thư mục project.
6. **Tuỳ chọn — OpenAI key** (cho `/generate-testcase … --openai`):

   ```bash
   printf '{"api_key": "sk-...", "model": "gpt-5"}\n' > ~/Projects/CLAUDE/openai_config.json
   chmod 600 ~/Projects/CLAUDE/openai_config.json
   cd <thư mục project> && python3 scripts/gen_testcases_openai.py --check
   ```

   Hoặc biến môi trường `OPENAI_API_KEY` (+ `OPENAI_MODEL`). Chạy tay: `python3 scripts/gen_testcases_openai.py MART-3129 [MART-3130 …]` → `tickets/<KEY>/testcases_<ngày>.csv`, tự validate. `--dry-run` để xem prompt mà không gọi OpenAI.

## 4. Cập nhật khi repo có bản mới

```bash
cd ~/Projects/qa-agents-team
git pull
bash install.sh --update -y
```

- `scripts/` và `.agents/skills/` luôn lấy bản mới. File khác trong project được ghi đè, bản cũ lưu `*.bak`.
- `CLAUDE.md` / `GEMINI.md` không bị ghi đè: bản mới ở `CLAUDE.md.new` để bạn tự gộp.
- File/skill đã bỏ được chuyển vào `<project>/.obsolete/<thời gian>/` (không xoá hẳn).
- Skill Claude: upload lại các file `dist/` có thay đổi (xoá bản cũ trùng tên trước). Cuối script in danh sách **skill cũ cần xoá** trong Settings.

### Lên v2 (từ bản có 10 skill)

Gộp còn 8 skill. Trong Claude → Settings → Skills, **xoá**: `validate-bug`, `jira-links-via-mcp`, `jira-via-antigravity`, `sprint-epics-via-antigravity` (và `execute-tcs-agent`, `create-bug-ticket` nếu từng upload), rồi upload toàn bộ `dist/`.

| Bản cũ | v2 |
|---|---|
| `jira-links-via-mcp` | `read-jira` |
| `validate-bug` + `verify-bug-jira` | `verify-bug-jira` (vẫn gõ `/validate-bug`) |
| `jira-via-antigravity`, `sprint-epics-via-antigravity` (agy + twg-jira) | `create-ticket` + `start-new-sprint` qua `jira_ops.py` |
| `create-bug-report` + `create-bug-ticket` | `create-bug-report` |
| `run-test` + `execute-tcs-agent` + `project/skills/*.md` | `run-test` (+ `references/`) |

`CLAUDE.md` v2 có mục **Running scripts** và **Jira rules** mà mọi skill dựa vào — nhớ gộp `CLAUDE.md.new`.

## 5. Lỗi hay gặp

| Triệu chứng | Xử lý |
|---|---|
| `missing Jira credentials` / `thiếu [...]` | Điền email + api_token (§3.1) |
| `401 bad email/API token` | Token copy thiếu (bắt đầu `ATATT`, ~192 ký tự) |
| `403 … from proxy` khi Claude chạy | Mạng Cowork chặn atlassian.net → Claude đưa lệnh, bạn chạy trong Terminal rồi nhắn "xong"; hoặc nhờ admin allowlist `ossworks.atlassian.net` |
| `403` trong Terminal | Thiếu quyền trong MART, hoặc chưa bật VPN công ty |
| `missing OpenAI key` / `OpenAI 401` | Tạo/sửa `~/Projects/CLAUDE/openai_config.json` (§3.6) |
| `OpenAI 429` | Hết quota hoặc bị rate limit — kiểm tra billing OpenAI |
| macOS chặn chạy script | `xattr -dr com.apple.quarantine .` trong thư mục repo |

Script đọc `jira_config.json` trước biến môi trường `JIRA_*`, nên biến cũ còn sót trong Terminal không còn gây lỗi 401.

## Đóng góp (maintainer)

1. **Skill:** sửa trực tiếp `skills/<tên>/`. Skill mới: thư mục mới có `SKILL.md` (frontmatter `name` = tên thư mục). Bỏ skill: xoá thư mục + thêm `skill:<tên>` vào `tools/obsolete.txt`.
2. **File project** (CLAUDE.md, scripts, guidelines…): sửa trong `project-template/`, hoặc từ project đang dùng:
   `python3 tools/export_from_project.py --src ~/Projects/<project> --name <Tên> --email <email>` (thay thông tin cá nhân bằng placeholder, báo nếu còn sót token/đường dẫn).
3. Kiểm tra: `python3 tools/check.py && python3 -m unittest discover -s tests` (CI chạy lại trên mỗi PR).
4. `git diff` → commit → PR.
