# AI-QA-Agent — bộ skill QA cho Claude (Cowork)

Bộ skill để Claude (Cowork) — và Antigravity/agy — làm QA trên **a2zflow**, Jira `ossworks.atlassian.net`, project **MART**.

## Lệnh nhanh (gõ trong chat Cowork)

| Lệnh | Làm gì |
|---|---|
| `/generate-testcase <MART-xxx \| link \| requirement>` | Sinh test case → CSV 14 cột → Google Sheet trong Drive folder `QA Testcases` |
| `/run-test <sheet URL> [MART-xxx] [TC_001-TC_020 \| all \| failed]` | Chạy TC từ Google Sheet trên a2zflow, ghi kết quả về sheet |
| `/create-bug-report` | Viết bug report theo mẫu team cho các TC FAILED |
| `/validate-bug MART-3190 [MART-3191…]` | Retest bug, chụp evidence, soạn comment Jira (ACCEPT PASSED / REOPEN) |
| `/create-ticket qc MART-… \| epic N \| bug … \| task …` | Tạo task QC / Epic sprint / Bug / task — luôn qua bảng review, chờ duyệt |
| "start new sprint" | Tạo 2 Epic → tạo task QC → dọn file cũ → báo cáo |

Luồng gợi ý: `/generate-testcase MART-xxx` → nhận link sheet → `/run-test <link> all` → `/create-bug-report`.

## Trong repo

```
skills/                 Skill Claude — install.sh đóng gói ra dist/*.zip để upload vào Claude
  run-test  validate-bug  create-bug-report  generate-testcase
  start-new-sprint  sprint-cleanup  sprint-epics-via-antigravity
  jira-via-antigravity  jira-links-via-mcp  verify-bug-jira
project-template/       Thư mục project QA (folder add vào Cowork)
  CLAUDE.md             Quy tắc cho Claude (Jira, lệnh nhanh, model theo việc)
  GEMINI.md             Quy tắc cho Antigravity (agy)
  00-index/README.md    Mục lục + quy ước đặt tên file
  guidelines/           Chuẩn QA + prompt sinh test case
  scripts/              jira_ops.py, jira_reader.py, validate_testcases_csv.py, sprint_cleanup.py
  skills/               Tài liệu tham khảo dùng chung (execute-tcs-ref/, start-new-sprint-detail.md,
                        delegate-tcs-antigravity.md)
  templates/            Brief/schema cho agy, mẫu writeback, run log
  setup/                Cài Antigravity
  .agents/skills/       Skill Antigravity (agy tự đọc khi chạy trong project)
install.sh              Cài / cập nhật cho từng người
tools/
  export_from_project.py  Maintainer: đưa thay đổi từ project của mình về repo
  obsolete.txt            File đã bỏ — install.sh --update chuyển sang *.bak, export bỏ qua
```

Skill và tài liệu cho Claude/agy viết bằng **tiếng Anh** để tiết kiệm token; Claude vẫn trả lời bằng tiếng Việt, còn test case, bug report, comment Jira viết bằng tiếng Anh. README và `install.sh` giữ tiếng Việt.

File trong repo dùng placeholder (`__PROJECT_DIR__`, `__QC_NAME__`…); `install.sh` điền đúng tên và đường dẫn của từng người. **Không commit token, `.env`, `tickets/`, `jira-out/`.**

## 1. Cần có trước

- macOS, **Claude Desktop** (gói có Cowork), `python3` (thiếu thì `xcode-select --install`), `git`.
- Tài khoản Jira `ossworks.atlassian.net` có quyền tạo issue trong MART.
- Chrome + extension Claude in Chrome (cho `run-test`, `validate-bug`).
- Tuỳ chọn: Antigravity CLI (`agy`) — xem `project-template/setup/antigravity-setup.md`.

## 2. Cài lần đầu

```bash
git clone https://github.com/pvanduy/AI-QA-Agent.git ~/Projects/qa-agents-team
cd ~/Projects/qa-agents-team
bash install.sh
```

Script hỏi tên và thư mục project (mặc định `~/Projects/qa-agents-project`), rồi:

1. Tạo thư mục project từ `project-template/`, điền tên + đường dẫn của bạn.
2. Tạo `~/Projects/CLAUDE/jira_config.json` rỗng (quyền 600), copy `jira_reader.py` vào đó. Có token rồi thì chạy `jira_ops.py check` luôn.
3. Đóng gói skill đã cá nhân hoá vào `dist/*.zip`.

Tuỳ chọn: `--name "Tên"`, `--project-dir ~/path`, `--claude-code` (cài thêm vào `~/.claude/skills`), `-y`.

## 3. Các bước làm tay

1. **Jira API token:** tạo tại https://id.atlassian.com/manage-profile/security/api-tokens → điền `email` + `api_token` vào `~/Projects/CLAUDE/jira_config.json`. Không gửi token cho ai, không dán vào chat.
2. **Kiểm tra:** `cd <thư mục project> && python3 scripts/jira_ops.py check` → phải thấy `OK — … user: <tên bạn>`.
3. **Upload skill:** Claude → Settings → Capabilities → Skills → *Upload skill* → lần lượt các file trong `dist/`.
4. **Connector:** Settings → Connectors → Google Drive (cho `/generate-testcase`).
5. **Cowork:** tạo task mới *liên kết với máy này* → Add folder: thư mục project.

## 4. Cập nhật khi repo có bản mới

```bash
cd ~/Projects/qa-agents-team
git pull
bash install.sh --update -y
```

- `scripts/` luôn lấy bản mới. Các file khác trong project được ghi đè, bản cũ lưu `*.bak`.
- `CLAUDE.md` / `GEMINI.md` không bị ghi đè: bản mới nằm ở `CLAUDE.md.new` để bạn tự gộp.
- Skill Claude: xoá skill cũ trùng tên trong Settings rồi upload lại file trong `dist/` (chỉ cần những skill có thay đổi — xem `git log --stat skills/`).

## 5. Lỗi hay gặp

| Triệu chứng | Xử lý |
|---|---|
| `ERROR: thiếu [...] trong jira_config.json` | Điền email + api_token (§3.1) |
| `401 sai email/API token` | Token copy thiếu (bắt đầu `ATATT`), hoặc biến `JIRA_*` trong Terminal ghi đè → `unset JIRA_BASE_URL JIRA_EMAIL JIRA_API_TOKEN` |
| `403 … from proxy` khi Claude chạy | Mạng Cowork chặn atlassian.net → Claude đưa lệnh, bạn chạy trong Terminal rồi nhắn "xong"; hoặc nhờ admin thêm `ossworks.atlassian.net` vào allowlist |
| `403 không có quyền` trong Terminal | Tài khoản thiếu quyền trong MART |
| macOS chặn chạy script | `xattr -dr com.apple.quarantine .` trong thư mục repo |

## Đóng góp (maintainer)

Sửa skill trong project của mình → đưa về repo:

1. Skill Claude: chép `SKILL.md` mới vào `skills/<tên>/` (hoặc nhờ Claude: "cập nhật repo skill").
2. File project: `python3 tools/export_from_project.py --src ~/Projects/<project của bạn> --name <Tên bạn> --email <email>` — copy vào `project-template/`, thay thông tin cá nhân bằng placeholder và báo lỗi nếu còn sót token/đường dẫn cá nhân.
3. `git diff` → commit → push (hoặc mở PR).
