#!/usr/bin/env python3
"""Cập nhật repo qa-agents-team từ project QA đang dùng (dành cho người maintain).

- Copy các file dùng chung của project (CLAUDE.md, GEMINI.md, guidelines/, scripts/,
  templates/, 00-index/, setup/antigravity-setup.md) vào project-template/.
- KHÔNG copy .agents/skills/: skill chỉ sửa ở skills/ của repo (install.sh sinh ra .agents/skills).
- Thay thông tin cá nhân bằng placeholder (__PROJECT_DIR__, __PROJECT_NAME__,
  __HOME__, __QC_NAME__) trong project-template/ và skills/ — install.sh sẽ điền lại
  cho từng người.
- Không bao giờ copy token, tickets/, jira-out/, jira/, backup, output.

Dùng (Terminal Mac, trong thư mục repo):
  python3 tools/export_from_project.py --src ~/Projects/johns-agents-project --name John
Sửa skill: sửa trực tiếp skills/<tên>/ trong repo, chạy python3 tools/check.py, rồi bash install.sh.
"""
import argparse, os, re, shutil, sys
from pathlib import Path

INCLUDE = ["CLAUDE.md", "GEMINI.md", "00-index", "guidelines", "scripts",
           "templates", "setup/antigravity-setup.md"]
SKIP_NAMES = {".DS_Store", "__pycache__", "jira_config.json", "openai_config.json", "*.bak", "*.new"}
TEXT_EXT = {".md", ".py", ".txt", ".json", ".csv", ".sh", ".yml", ".yaml", ""}


def personal_rules(home, pname, name, email):
    rules = [
        (re.escape(f"{home}/Projects/{pname}"), "__PROJECT_DIR__"),
        (re.escape(f"~/Projects/{pname}"), "__PROJECT_DIR__"),
        (re.escape(pname), "__PROJECT_NAME__"),
        (re.escape(home), "__HOME__"),
        (r"\b\d{6}:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<accountId Jira của bạn>"),
        (rf"\b{re.escape(name)}\b", "__QC_NAME__"),
    ]
    if email:
        rules.insert(0, (re.escape(email), "<email Jira của bạn>"))
    return [(re.compile(p), r) for p, r in rules]


def scrub(path, rules):
    if path.suffix.lower() not in TEXT_EXT:
        return False
    try:
        s = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return False
    t = s
    for rx, rep in rules:
        t = rx.sub(rep, t)
    if t != s:
        path.write_text(t, encoding="utf-8")
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="thư mục project QA đang dùng")
    ap.add_argument("--name", required=True, help="tên QC của bạn trong file (vd John)")
    ap.add_argument("--home", default=str(Path.home()), help="home thật trên Mac (mặc định ~)")
    ap.add_argument("--email", default="", help="email Jira của bạn (để xoá khỏi file)")
    ap.add_argument("--project-name", default=None, help="mặc định: tên thư mục --src")
    a = ap.parse_args()

    repo = Path(__file__).resolve().parent.parent
    src = Path(os.path.expanduser(a.src)).resolve()
    pname = a.project_name or src.name
    tpl = repo / "project-template"

    for item in INCLUDE:
        s, d = src / item, tpl / item
        if not s.exists():
            print(f"  ! bỏ qua (không có): {item}")
            continue
        if d.exists():
            shutil.rmtree(d) if d.is_dir() else d.unlink()
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_dir():
            shutil.copytree(s, d, ignore=shutil.ignore_patterns(*SKIP_NAMES))
        else:
            shutil.copy2(s, d)
        print(f"  ✔ {item}")

    obs = repo / "tools" / "obsolete.txt"
    if obs.exists():
        for line in obs.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("skill:"):
                x = tpl / line
                if x.is_dir():
                    shutil.rmtree(x); print(f"  - bỏ (obsolete): {line}")
                elif x.exists():
                    x.unlink(); print(f"  - bỏ (obsolete): {line}")

    rules = personal_rules(a.home.rstrip("/"), pname, a.name, a.email)
    changed = [p for base in (tpl, repo / "skills") for p in base.rglob("*")
               if p.is_file() and scrub(p, rules)]
    print(f"  ✔ đã thay placeholder trong {len(changed)} file")

    # Kiểm tra sót thông tin cá nhân
    leaks = []
    for base in (tpl, repo / "skills"):
        for p in base.rglob("*"):
            if p.is_file() and p.suffix.lower() in TEXT_EXT:
                try:
                    txt = p.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                if re.search(r"ATATT[0-9A-Za-z_\-=]{20,}", txt) or pname in txt or a.home in txt:
                    leaks.append(str(p.relative_to(repo)))
    if leaks:
        print("  ✘ Còn thông tin cá nhân/token trong:", *leaks, sep="\n    ")
        sys.exit(1)
    print("  ✔ không còn token / đường dẫn cá nhân")


if __name__ == "__main__":
    main()
