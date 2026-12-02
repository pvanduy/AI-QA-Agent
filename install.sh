#!/usr/bin/env bash
# AI-QA-Agent — cài / cập nhật bộ skill QA a2zflow cho một thành viên (macOS).
#
# Dùng:  bash install.sh [tuỳ chọn]
#   --name "Tên"          Tên hiển thị (Owner test case, field QC)    [mặc định: tên user macOS]
#   --project-dir PATH    Thư mục project QA                          [mặc định: ~/Projects/qa-agents-project]
#   --update              Ghi đè file template đã có (bản cũ lưu *.bak);
#                         CLAUDE.md / GEMINI.md đã có → bản mới ra *.new để tự gộp
#   --claude-code         Cài thêm skill vào ~/.claude/skills (Claude Code CLI)
#   --no-open             Không mở Finder ở cuối
#   -y                    Không hỏi, dùng mặc định / giá trị lần trước
#
# Nguồn duy nhất của skill là skills/. Script đóng gói chúng ra dist/*.zip (Claude) và
# chép vào <project>/.agents/skills/ (Antigravity).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
NAME=""; PROJECT_DIR=""; DO_CC=0; YES=0; UPDATE=0; OPEN=1
CONF="$HOME/.qa-agents-team.conf"            # nhớ tên + thư mục project
[ -f "$CONF" ] && . "$CONF"
while [ $# -gt 0 ]; do
  case "$1" in
    --name) NAME="$2"; shift 2;;
    --project-dir) PROJECT_DIR="$2"; shift 2;;
    --update) UPDATE=1; shift;;
    --claude-code) DO_CC=1; shift;;
    --no-open) OPEN=0; shift;;
    -y) YES=1; shift;;
    -h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "Tham số không hợp lệ: $1 (xem --help)"; exit 1;;
  esac
done

ok()   { printf "  \033[32m✔\033[0m %s\n" "$*"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$*"; }
step() { printf "\n\033[1m%s\033[0m\n" "$*"; }
ask()  { local q="$1" def="$2" ans; if [ $YES = 1 ]; then echo "$def"; return; fi
         read -r -p "$q [$def]: " ans </dev/tty; echo "${ans:-$def}"; }

# Thư mục local trong project-template không bao giờ được phát hành
EXCLUDE_DIRS='tickets jira jira-out outputs __pycache__ .obsolete'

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

personalize() { # file... — điền placeholder; báo nếu còn sót
  python3 - "$HOME" "$PROJECT_DIR" "$PROJECT_NAME" "$NAME" "$@" <<'PY'
import re, sys
home, proj, pname, name, *files = sys.argv[1:]
for f in files:
    try: s = open(f, encoding="utf-8").read()
    except (UnicodeDecodeError, IsADirectoryError): continue
    t = (s.replace("__PROJECT_DIR__", proj).replace("__PROJECT_NAME__", pname)
          .replace("__HOME__", home).replace("__QC_NAME__", name))
    if t != s: open(f, "w", encoding="utf-8").write(t)
    left = set(re.findall(r"__[A-Z][A-Z_]+__", t))
    if left: print(f"  ! placeholder chưa điền trong {f}: {', '.join(sorted(left))}")
PY
}

list_files() { # dir → đường dẫn tương đối của mọi file phát hành
  ( cd "$1" && find . \( $(printf -- '-name %s -o ' $EXCLUDE_DIRS) -false \) -prune -o \
      -type f ! -name .DS_Store ! -name '*.pyc' -print | sed 's|^\./||' | sort )
}

# ---------- 2. Công cụ ----------
step "2. Kiểm tra công cụ"
for c in python3 zip; do
  if command -v "$c" >/dev/null 2>&1; then ok "$c: $(command -v "$c")"
  else warn "$c: chưa có — cài Xcode Command Line Tools: xcode-select --install"; exit 1; fi
done

# ---------- 3. Project folder ----------
step "3. Tạo / cập nhật thư mục project"
mkdir -p "$PROJECT_DIR/tickets" "$PROJECT_DIR/jira-out" "$PROJECT_DIR/jira"
TMPF="$(mktemp)"; trap 'rm -f "$TMPF"' EXIT
list_files "$HERE/project-template" | while read -r rel; do
  dst="$PROJECT_DIR/$rel"; mkdir -p "$(dirname "$dst")"
  cp "$HERE/project-template/$rel" "$TMPF"; personalize "$TMPF"
  if [ ! -e "$dst" ]; then cp "$TMPF" "$dst"; ok "Mới: $rel"; continue; fi
  cmp -s "$TMPF" "$dst" && continue
  case "$rel" in
    scripts/*) cp "$TMPF" "$dst"; ok "Cập nhật: $rel";;                 # script luôn bản mới
    CLAUDE.md|GEMINI.md)
      if [ $UPDATE = 1 ]; then cp "$TMPF" "$dst.new"; warn "$rel đã có — bản mới ở $rel.new, tự so rồi gộp"
      else warn "Giữ nguyên: $rel (chạy --update để lấy bản mới)"; fi;;
    *)
      if [ $UPDATE = 1 ]; then cp "$dst" "$dst.bak"; cp "$TMPF" "$dst"; ok "Cập nhật: $rel (bản cũ: $rel.bak)"
      else warn "Giữ nguyên: $rel (chạy --update để lấy bản mới)"; fi;;
  esac
done

# Skill cho Antigravity: luôn thay bằng bản mới (sinh từ skills/, không sửa tay trong project)
mkdir -p "$PROJECT_DIR/.agents/skills"
for d in "$HERE"/skills/*/; do
  s="$(basename "$d")"; t="$PROJECT_DIR/.agents/skills/$s"
  rm -rf "$t"; cp -R "$d" "$t"; find "$t" -name .DS_Store -delete
  personalize $(find "$t" -type f)
done
ok "Skill Antigravity: $PROJECT_DIR/.agents/skills ($(ls "$HERE/skills" | wc -l | tr -d ' ') skill)"

# File / skill đã bỏ (tools/obsolete.txt) → chuyển vào .obsolete/<thời gian>/, không xoá
OBS_DIR="$PROJECT_DIR/.obsolete/$(date +%Y%m%d-%H%M%S)"
RETIRED=()
while read -r line; do
  case "$line" in ''|'#'*) continue;; skill:*) RETIRED+=("${line#skill:}"); continue;; esac
  t="$PROJECT_DIR/$line"
  if [ -e "$t" ]; then
    mkdir -p "$(dirname "$OBS_DIR/$line")"; mv "$t" "$OBS_DIR/$line"; warn "Đã bỏ: $line → .obsolete/"
  fi
done < <(sed 's/[[:space:]]*$//' "$HERE/tools/obsolete.txt")
ok "Project sẵn sàng: $PROJECT_DIR"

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
if [ $DO_CC = 1 ]; then
  for s in "${RETIRED[@]+"${RETIRED[@]}"}"; do
    [ -d "$HOME/.claude/skills/$s" ] && rm -rf "$HOME/.claude/skills/$s" && warn "Gỡ skill cũ: ~/.claude/skills/$s"
  done
  ok "Đã cài vào ~/.claude/skills (Claude Code)"
fi

# ---------- Xong ----------
step "XONG — còn vài bước làm tay (README.md §3)"
cat <<EOF
  1. Upload skill:  Claude → Settings → Capabilities → Skills → Upload skill, lần lượt:
$(ls "$DIST" | sed 's/^/                      dist\//')
     Skill trùng tên: xoá bản cũ rồi upload lại.
EOF
if [ ${#RETIRED[@]} -gt 0 ]; then
  echo "     Xoá các skill cũ nếu còn trong Settings: ${RETIRED[*]}"
fi
cat <<EOF
  2. Connector:     Settings → Connectors → Google Drive; Chrome + extension Claude in Chrome.
  3. Cowork:        tạo task mới, link với máy này, Add folder: $PROJECT_DIR
  4. Thử:           /generate-testcase MART-xxxx   hoặc   "start new sprint"
EOF
if [ $OPEN = 1 ] && [ $YES = 0 ] && [ -t 1 ]; then open "$DIST" 2>/dev/null || true; fi
