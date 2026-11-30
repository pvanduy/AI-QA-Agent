#!/usr/bin/env bash
# QA Agents — team setup (macOS)
# Cài bộ skill QA a2zflow cho một thành viên: project folder + skill Claude (+ skill Antigravity).
#
# Dùng:  cd qa-agents-team && bash install.sh
# Tuỳ chọn:
#   --name "Tên"          Tên hiển thị (Owner test case, bảng review, field QC)  [mặc định: tên user macOS]
#   --project-dir PATH    Thư mục project QA                                     [mặc định: ~/Projects/qa-agents-project]
#   --update              Cập nhật project đã có: ghi đè mọi file từ template (bản cũ lưu .bak);
#                         riêng CLAUDE.md / GEMINI.md đã có thì ghi bản mới ra *.new để bạn tự so
#   --claude-code         Cài thêm skill vào ~/.claude/skills (cho Claude Code CLI)
#   -y                    Không hỏi lại, dùng mặc định
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
NAME=""; PROJECT_DIR=""; DO_CC=0; YES=0; UPDATE=0
CONF="$HOME/.qa-agents-team.conf"   # nhớ tên + thư mục project cho lần chạy sau
[ -f "$CONF" ] && . "$CONF"
while [ $# -gt 0 ]; do
  case "$1" in
    --name) NAME="$2"; shift 2;;
    --project-dir) PROJECT_DIR="$2"; shift 2;;
    --update) UPDATE=1; shift;;
    --claude-code) DO_CC=1; shift;;
    -y) YES=1; shift;;
    -h|--help) sed -n '2,13p' "$0"; exit 0;;
    *) echo "Tham số không hợp lệ: $1"; exit 1;;
  esac
done

ok()   { printf "  \033[32m✔\033[0m %s\n" "$*"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$*"; }
step() { printf "\n\033[1m%s\033[0m\n" "$*"; }
ask()  { local q="$1" def="$2" ans; if [ $YES = 1 ]; then echo "$def"; return; fi
         read -r -p "$q [$def]: " ans </dev/tty; echo "${ans:-$def}"; }

# ---------- 1. Thông tin ----------
step "1. Thông tin cá nhân"
DEF_NAME="${NAME:-$(id -F 2>/dev/null || whoami)}"
DEF_DIR="${PROJECT_DIR:-$HOME/Projects/qa-agents-project}"
NAME="$(ask 'Tên của bạn (Owner test case / field QC)' "$DEF_NAME")"
PROJECT_DIR="$(ask 'Thư mục project QA' "$DEF_DIR")"
PROJECT_DIR="${PROJECT_DIR/#\~/$HOME}"; PROJECT_DIR="${PROJECT_DIR%/}"
PROJECT_NAME="$(basename "$PROJECT_DIR")"
printf 'NAME=%q\nPROJECT_DIR=%q\n' "$NAME" "$PROJECT_DIR" > "$CONF"
ok "Tên: $NAME"; ok "Project: $PROJECT_DIR"

personalize() { # file...
  python3 - "$HOME" "$PROJECT_DIR" "$PROJECT_NAME" "$NAME" "$@" <<'PY'
import sys
home, proj, pname, name, *files = sys.argv[1:]
for f in files:
    try: s = open(f, encoding="utf-8").read()
    except UnicodeDecodeError: continue
    t = (s.replace("__PROJECT_DIR__", proj).replace("__PROJECT_NAME__", pname)
          .replace("__HOME__", home).replace("__QC_NAME__", name))
    if t != s: open(f, "w", encoding="utf-8").write(t)
PY
}

# ---------- 2. Kiểm tra công cụ ----------
step "2. Kiểm tra công cụ"
for c in python3 zip; do
  if command -v "$c" >/dev/null 2>&1; then ok "$c: $(command -v $c)"
  else warn "$c: chưa có — cài Xcode Command Line Tools: xcode-select --install"; exit 1; fi
done

# ---------- 3. Project folder ----------
step "3. Tạo / cập nhật thư mục project"
mkdir -p "$PROJECT_DIR/tickets" "$PROJECT_DIR/jira-out"
TMPF="$(mktemp)"
( cd "$HERE/project-template" && find . -type f ! -name .DS_Store ! -path '*/__pycache__/*' ) | while read -r f; do
  rel="${f#./}"; dst="$PROJECT_DIR/$rel"
  mkdir -p "$(dirname "$dst")"
  cp "$HERE/project-template/$rel" "$TMPF"; personalize "$TMPF"
  if [ ! -e "$dst" ]; then cp "$TMPF" "$dst"; ok "Mới: $rel"; continue; fi
  cmp -s "$TMPF" "$dst" && continue
  case "$rel" in
    scripts/*) cp "$TMPF" "$dst"; ok "Cập nhật: $rel";;               # script luôn bản mới
    CLAUDE.md|GEMINI.md)
      if [ $UPDATE = 1 ]; then cp "$TMPF" "$dst.new"; warn "$rel đã có — bản mới ở $rel.new, tự so rồi gộp"
      else warn "Giữ nguyên: $rel"; fi;;
    *)
      if [ $UPDATE = 1 ]; then cp "$dst" "$dst.bak"; cp "$TMPF" "$dst"; ok "Cập nhật: $rel (bản cũ: $rel.bak)"
      else warn "Giữ nguyên file đã có: $rel (chạy --update để lấy bản mới)"; fi;;
  esac
done
rm -f "$TMPF"

# Dọn file đã bỏ khỏi template (tools/obsolete.txt) — chuyển sang .bak, không xoá hẳn
if [ -f "$HERE/tools/obsolete.txt" ]; then
  grep -v '^\s*#' "$HERE/tools/obsolete.txt" | sed '/^\s*$/d' | while read -r rel; do
    t="$PROJECT_DIR/$rel"
    if [ -e "$t" ] && [ ! -e "$t.bak" ]; then mv "$t" "$t.bak"; warn "Đã bỏ: $rel (lưu $rel.bak)"; fi
  done
fi
ok "Project sẵn sàng: $PROJECT_DIR"
ok "Skill Antigravity (agy) nằm sẵn ở $PROJECT_DIR/.agents/skills, quy tắc ở GEMINI.md"

# ---------- 4. Jira token ----------
step "4. Jira API token"
CFG_DIR="$HOME/Projects/CLAUDE"; CFG="$CFG_DIR/jira_config.json"
mkdir -p "$CFG_DIR"
cp "$PROJECT_DIR/scripts/jira_reader.py" "$CFG_DIR/jira_reader.py"
if [ ! -e "$CFG" ]; then
  printf '{"base_url": "https://ossworks.atlassian.net", "email": "", "api_token": ""}\n' > "$CFG"
  chmod 600 "$CFG"
fi
if python3 -c "import json,sys; c=json.load(open(sys.argv[1])); sys.exit(0 if c.get('email') and c.get('api_token') else 1)" "$CFG"; then
  ok "Đã có token trong $CFG — kiểm tra kết nối:"
  ( cd "$PROJECT_DIR" && python3 scripts/jira_ops.py check ) || warn "Kết nối Jira lỗi — xem README.md §5"
else
  warn "Mở $CFG, điền email + api_token (tạo token: https://id.atlassian.com/manage-profile/security/api-tokens)"
  warn "Rồi kiểm tra: cd \"$PROJECT_DIR\" && python3 scripts/jira_ops.py check"
fi

# ---------- 5. Đóng gói skill Claude ----------
step "5. Đóng gói skill Claude"
DIST="$HERE/dist"; rm -rf "$DIST"; mkdir -p "$DIST"
for d in "$HERE"/skills/*/; do
  s="$(basename "$d")"; tmp="$(mktemp -d)"; cp -R "$d" "$tmp/$s"
  personalize $(find "$tmp/$s" -type f)
  ( cd "$tmp" && zip -qr "$DIST/$s.zip" "$s" -x '*.DS_Store' )
  if [ $DO_CC = 1 ]; then
    mkdir -p "$HOME/.claude/skills"; rm -rf "$HOME/.claude/skills/$s"; cp -R "$tmp/$s" "$HOME/.claude/skills/$s"
  fi
  rm -rf "$tmp"; ok "dist/$s.zip"
done
if [ $DO_CC = 1 ]; then ok "Đã cài vào ~/.claude/skills (Claude Code)"; fi

# ---------- Xong ----------
step "XONG — còn vài bước làm tay (chi tiết: README.md §3)"
cat <<EOF
  1. Upload skill:  Claude → Settings → Capabilities → Skills → Upload skill, lần lượt:
$(ls "$DIST" | sed 's/^/                      dist\//')
     (Cập nhật: skill trùng tên thì xoá bản cũ rồi upload lại, hoặc chỉ upload skill đã đổi.)
  2. Connector:     Settings → Connectors → Google Drive (cho /generate-testcase); Chrome + Claude in Chrome.
  3. Cowork:        tạo task mới, link với máy này, Add folder: $PROJECT_DIR
  4. Thử:           nhắn Claude "start new sprint" hoặc /generate-testcase MART-xxxx
EOF
open "$DIST" 2>/dev/null || true
