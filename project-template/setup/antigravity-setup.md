# Set up Antigravity as a sub-agent for Claude (Cowork / Claude Code)

Goal: Claude orchestrates (reads TCs, batches, judges verdicts, writes the sheet, drafts bugs); Antigravity CLI (`agy`, on Gemini quota) does the token-heavy UI work. Updated: 2026-10-31 (v2: agy captures evidence + writes sheet option A).

```
Claude (Cowork or Claude Code) ──MCP──▶ antigravity-mcp-server ──▶ agy -p (headless)
```

## 0. Requirements
- __QC_NAME__'s Mac, Node.js ≥ 18 (`node -v`), Homebrew.
- A Google account for Antigravity.
- **Unverified:** whether headless `agy` can drive a browser on its own (headless docs don't say). Do step 5 (smoke test) before real batches.

## 1. Install and sign in to Antigravity CLI
1. Install per https://antigravity.google/docs/install/
2. Run `agy` (interactive) once → sign in with Google. Headless reuses this credential cache.
3. Check: `agy --version`, `agy models` (note the flash/pro model slugs), `which agy`, `which npx`.

## 2. agy permissions (no skip-permissions)
`~/.gemini/antigravity-cli/settings.json` — allow only what's needed. agy must write `status.json`, `results.json`, `evidence/*.png`, `writeback-verify.json` into the project's run folder (see `skills/delegate-tcs-antigravity.md` §2), e.g.:
```json
{ "permissions": { "allow": [
  "command(npx playwright)",
  "write_file(__HOME__/qa-runs/)",
  "write_file(__PROJECT_DIR__/tickets/)"
] } }
```
Option A (agy writes Google Sheet): agy's browser must be signed in to Google with edit access. Otherwise use option B (user pastes).
Note: a tool lacking permission is **soft-denied** (exit 0, only a stderr notice) → results look finished but miss steps. Bridge `@trishchuk/antigravity-mcp-server` enables `--dangerously-skip-permissions` by default for `bg-`/`batch-` tools → avoid those with the real app, or accept the risk knowingly.

## 3a. Connect to Cowork (via Claude Desktop)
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
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:<folder containing agy>"
      }
    }
  }
}
```
   Absolute paths + `PATH` are required (macOS GUI apps don't read the shell PATH).
3. Cmd+Q Claude Desktop → reopen → Settings → Developer: `antigravity` = running.
4. Open a Cowork task **linked to this Mac**. Tools appear as `…antigravity…` (`ask-antigravity`, `delegate-antigravity`, `health`, `list-models`…). The Mac must stay on with the app open during runs.

## 3b. Or Claude Code (Terminal)
```bash
npm install -g @anthropic-ai/claude-code
cd ~/qa-runs && claude            # sign in the first time
claude mcp add antigravity -- npx -y @trishchuk/antigravity-mcp-server
```
Copy `.agents/skills/execute-tcs-agent/SKILL.md` (renamed `execute-tcs-agent.md`) + `skills/delegate-tcs-antigravity.md` into `~/qa-runs`, and add to `~/qa-runs/CLAUDE.md`:
> When running TCs: follow `delegate-tcs-antigravity.md` — delegate UI work to Antigravity; Claude only orchestrates, reviews and writes the sheet per `execute-tcs-agent.md`.

## 4. Choosing
| | Cowork (3a) | Claude Code (3b) |
|---|---|---|
| Writing Google Sheet | Via signed-in Chrome (existing skill) | Needs another way (CSV export / connector) |
| Best for | Manual TC runs as today | Generating + running Playwright scripts |

## 5. Smoke test (required before real batches)
Tell Claude: "call antigravity `health`, then delegate 1 TC: TC_001 MART-3124". Passes when:
- `agy` opens `https://dev.a2zflow.ai/en/overview` with a signed-in session,
- writes `status.json`, `results.json` (per `templates/agy-results.schema.json`) and at least 1 image `evidence/TC_001_1.png` into `tickets/MART-3124/runs/<date>_smoke/batch-01/`,
- (option A) writes 1 test row into the sheet and returns `writeback-verify.json` with `readback_match: true`,
- Claude can verify the results.
If `agy` can't drive the browser → pivot: have `agy` generate Playwright scripts for `Automation` TCs, run them (0 tokens), Claude only reads the report.

## Smoke test result 2026-10-31 (TC_001 MART-3124)
- `health` OK: agy 1.4.11, signed in; models: Gemini 3.8 Flash (Low/Medium/High), Claude Sonnet/Opus 4.6, GPT-OSS 120B.
- agy has MCP `chrome` (navigate_page, click, type_text, take_screenshot…) → **can drive the browser and capture images** (`evidence/TC_001_1.png`, correct Edit Output screen, "3 records").
- Run 1: headless auto-denied `command` → no output. Fix: forbid `run_command` in the prompt (now in the template) or add an allow-rule.
- Run 2: agy finished the TC (created draft `QA-AUTO-20261031-TC_001`, tested RSS, opened Edit Output, captured, clicked Cancel) but `write_file results.json` was **auto-denied** → agy stopped, no output. The image was saved because MCP `chrome` (take_screenshot) wrote it, not agy's `write_file`. Confirmed with a separate `write_file` test: stderr `a tool required the "write_file" permission … auto-denied`.
  → **Root cause:** Mac `settings.json` lacked `write_file(__PROJECT_DIR__/tickets/)` (section 2). Template still writes after each TC + timeout ≥30 min to limit result loss.
- Bridge tool `delegate-antigravity` is a git-worktree code tool + skip-permissions → use `ask-antigravity` for TCs.
- Not yet tested: writing Google Sheet (option A).

## 6. Common errors
| Symptom | Fix |
|---|---|
| Server not running / `npx: not found` | Wrong `command` or `PATH` in config |
| `agy` says not signed in | Run `agy` interactive again |
| Results miss steps, exit 0 | Soft-denied permission → update `settings.json` |
| Evidence images but no `results.json`/`status.json` | Missing allow-rule `write_file(<project folder>/tickets/)` — images come from MCP chrome |
| Invalid model (exit 1) | Use the exact slug/label from `agy models` |
| Long batch cut off | `--print-timeout 15m` or smaller batches |
| stderr: `a tool required the "command" permission … auto-denied` | Forbid `run_command` in the prompt, or add `command(<prefix>)` to settings.json |
| Cowork says device didn't respond after 60 s | agy still running on the Mac → poll `status.json`, don't call again |
| Resume returns an old answer | Bridge replay bug on resume → start a new conversation |

## Sources
- https://antigravity.google/docs/cli/headless/
- https://github.com/x51xxx/antigravity-mcp-server
- Alternative bridge: https://github.com/SinanTufekci/agent-intern
