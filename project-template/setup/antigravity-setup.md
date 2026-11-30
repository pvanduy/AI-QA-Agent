# Setup Antigravity làm sub-agent cho Claude (Cowork / Claude Code)

Mục tiêu: Claude điều phối (đọc TC, chia batch, chấm verdict, ghi sheet, draft bug); Antigravity CLI (`agy`, chạy bằng quota Gemini) làm phần thao tác UI tốn token. Cập nhật: 2026-10-31 (v2: agy chụp evidence + ghi sheet option A).

```
Claude (Cowork hoặc Claude Code) ──MCP──▶ antigravity-mcp-server ──▶ agy -p (headless)
```

## 0. Điều kiện
- MacBook của __QC_NAME__, Node.js ≥ 18 (`node -v`), Homebrew.
- Tài khoản Google dùng cho Antigravity.
- **Chưa kiểm chứng:** `agy` headless có tự điều khiển browser được không (docs headless không nhắc). Làm bước 5 (smoke test) trước khi giao batch thật.

## 1. Cài và đăng nhập Antigravity CLI
1. Cài theo https://antigravity.google/docs/install/
2. Chạy `agy` (interactive) một lần → đăng nhập Google. Headless dùng credential cache này.
3. Kiểm tra: `agy --version`, `agy models` (ghi lại slug model flash/pro), `which agy`, `which npx`.

## 2. Quyền cho agy (không dùng skip-permissions)
`~/.gemini/antigravity-cli/settings.json` — chỉ cho đúng những gì cần. agy cần ghi `status.json`, `results.json`, `evidence/*.png`, `writeback-verify.json` vào thư mục run trong project (xem `skills/delegate-tcs-antigravity.md` §2), ví dụ:
```json
{ "permissions": { "allow": [
  "command(npx playwright)",
  "write_file(__HOME__/qa-runs/)",
  "write_file(__PROJECT_DIR__/tickets/)"
] } }
```
Option A (agy ghi Google Sheet): browser của agy phải đăng nhập Google có quyền edit sheet. Không thì dùng option B (user paste).
Lưu ý: tool cần quyền mà không có sẽ bị **soft-deny** (exit 0, chỉ có notice ở stderr) → kết quả trông như chạy xong nhưng thiếu bước. Bridge `@trishchuk/antigravity-mcp-server` mặc định bật `--dangerously-skip-permissions` cho tool `bg-`/`batch-` → tránh dùng 2 tool đó với app thật, hoặc chấp nhận rủi ro có ý thức.

## 3a. Gắn vào Cowork (qua Claude Desktop)
1. `mkdir -p ~/qa-runs`
2. Claude Desktop → Settings → Developer → Edit Config (`~/Library/Application Support/Claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "antigravity": {
      "command": "/opt/homebrew/bin/npx",
      "args": ["-y", "@trishchuk/antigravity-mcp-server"],
      "env": {
        "AGY_MCP_CWD": "__HOME__/qa-runs",
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:<thư mục chứa agy>"
      }
    }
  }
}
```
   Bắt buộc đường dẫn tuyệt đối + `PATH` (app GUI macOS không đọc PATH của shell).
3. Cmd+Q Claude Desktop → mở lại → Settings → Developer: `antigravity` = running.
4. Mở task Cowork **liên kết với máy này**. Tool xuất hiện dạng `…antigravity…` (`ask-antigravity`, `delegate-antigravity`, `health`, `list-models`…). Máy phải bật + app mở trong suốt lúc chạy.

## 3b. Hoặc Claude Code (Terminal)
```bash
npm install -g @anthropic-ai/claude-code
cd ~/qa-runs && claude            # đăng nhập lần đầu
claude mcp add antigravity -- npx -y @trishchuk/antigravity-mcp-server
```
Copy `.agents/skills/execute-tcs-agent/SKILL.md` (đổi tên `execute-tcs-agent.md`) + `skills/delegate-tcs-antigravity.md` vào `~/qa-runs`, và thêm vào `~/qa-runs/CLAUDE.md`:
> Khi chạy TC: theo `delegate-tcs-antigravity.md` — giao thao tác UI cho Antigravity, Claude chỉ điều phối, review và ghi sheet theo `execute-tcs-agent.md`.

## 4. Chọn cách
| | Cowork (3a) | Claude Code (3b) |
|---|---|---|
| Ghi Google Sheet | Qua Chrome đã login (skill hiện có) | Cần cách khác (export CSV / connector) |
| Hợp với | Chạy manual TC như hiện tại | Sinh + chạy Playwright script |

## 5. Smoke test (bắt buộc trước batch thật)
Nhắn Claude: "gọi tool `health` của antigravity, rồi delegate 1 TC: TC_001 MART-3124". Đạt khi:
- `agy` mở được `https://dev.a2zflow.ai/en/overview` với session đã đăng nhập,
- ghi được `status.json`, `results.json` (đúng `templates/agy-results.schema.json`) và ít nhất 1 ảnh `evidence/TC_001_1.png` vào `tickets/MART-3124/runs/<date>_smoke/batch-01/`,
- (nếu dùng option A) ghi được 1 dòng thử vào sheet và trả `writeback-verify.json` với `readback_match: true`,
- Claude kiểm chứng lại được kết quả.
Nếu `agy` không điều khiển được browser → chuyển hướng: cho `agy` sinh Playwright script cho TC `Automation`, chạy script (0 token), Claude chỉ đọc report.

## Kết quả smoke test 2026-10-31 (TC_001 MART-3124)
- `health` OK: agy 1.4.11, đã đăng nhập; model: Gemini 3.8 Flash (Low/Medium/High), Claude Sonnet/Opus 4.6, GPT-OSS 120B.
- agy có MCP `chrome` (navigate_page, click, type_text, take_screenshot…) → **điều khiển được browser, chụp được ảnh** (`evidence/TC_001_1.png`, đúng màn Edit Output, "3 records").
- Lần 1: headless auto-deny quyền `command` → không output. Cách xử lý: cấm `run_command` trong prompt (đã đưa vào template) hoặc thêm allow-rule.
- Lần 2: agy chạy xong TC (tạo draft `QA-AUTO-20261031-TC_001`, test RSS, mở Edit Output, chụp ảnh, bấm Cancel) nhưng `write_file results.json` bị **auto-deny** → agy dừng, không output. Ảnh lưu được vì do MCP `chrome` (take_screenshot) ghi, không qua `write_file` của agy. Đã xác nhận bằng lệnh thử `write_file` riêng: stderr `a tool required the "write_file" permission … auto-denied`.
  → **Nguyên nhân gốc:** `settings.json` trên Mac chưa có `write_file(__PROJECT_DIR__/tickets/)` (mục 2). Template vẫn ghi sau mỗi TC + timeout ≥30 phút để giảm rủi ro mất kết quả.
- Tool `delegate-antigravity` của bridge là tool code trong git worktree + skip-permissions → dùng `ask-antigravity` cho TC.
- Chưa test: ghi Google Sheet (option A).

## 6. Lỗi hay gặp
| Triệu chứng | Xử lý |
|---|---|
| Server không chạy / `npx: not found` | Sai `command` hoặc `PATH` trong config |
| `agy` báo chưa đăng nhập | Chạy `agy` interactive lại |
| Kết quả thiếu bước, exit 0 | Soft-deny quyền → bổ sung `settings.json` |
| Có ảnh evidence nhưng không có `results.json`/`status.json` | Thiếu allow-rule `write_file(<thư mục project>/tickets/)` — ảnh do MCP chrome ghi nên vẫn có |
| Model không hợp lệ (exit 1) | Dùng slug/label đúng từ `agy models` |
| Batch dài bị cắt | `--print-timeout 15m` hoặc chia batch nhỏ hơn |
| stderr: `a tool required the "command" permission … auto-denied` | Prompt cấm `run_command`, hoặc thêm `command(<prefix>)` vào settings.json |
| Cowork báo device không phản hồi sau 60 s | agy vẫn chạy trên máy → poll `status.json`, không gọi lại |
| Resume trả lại câu trả lời cũ | Bug replay của bridge khi resume → mở conversation mới |

## Nguồn
- https://antigravity.google/docs/cli/headless/
- https://github.com/x51xxx/antigravity-mcp-server
- Bridge thay thế: https://github.com/SinanTufekci/agent-intern
