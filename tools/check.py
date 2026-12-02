#!/usr/bin/env python3
"""Kiểm tra tính nhất quán của repo trước khi commit / trong CI. Chỉ dùng stdlib.

  python3 tools/check.py

Kiểm tra:
  1. skills/<tên>/SKILL.md có frontmatter name = tên thư mục, description 1..1024 ký tự.
  2. Mọi tham chiếu skill `x` trong skill/tài liệu trỏ tới skill có thật.
  3. Mọi references/<file> và scripts/<file> được nhắc tới đều tồn tại.
  4. Không còn nhắc tới skill đã bỏ (tools/obsolete.txt, dòng skill:).
  5. Chỉ dùng placeholder đã biết; không có token / đường dẫn cá nhân.
  6. Mọi file .py compile được.
Exit 0 = OK, 1 = có lỗi.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
TPL = ROOT / "project-template"
PLACEHOLDERS = {"__PROJECT_DIR__", "__PROJECT_NAME__", "__HOME__", "__QC_NAME__"}
LOCAL_DIRS = {"tickets", "jira", "jira-out", "outputs", "__pycache__", ".obsolete"}
# Tên dễ nhầm với skill nhưng không phải skill của repo này
NOT_SKILLS = {"twg-jira", "twg", "twg-setup"}

errors = []


def err(path, msg):
    errors.append(f"{path.relative_to(ROOT) if isinstance(path, Path) else path}: {msg}")


def text_files():
    for base in (SKILLS, TPL, ROOT / "tools"):
        for p in sorted(base.rglob("*")):
            if p.is_file() and not (LOCAL_DIRS & set(p.relative_to(ROOT).parts)) \
                    and p.suffix in {".md", ".txt", ".py", ".json", ".csv", ".sh"}:
                yield p
    for p in (ROOT / "README.md", ROOT / "install.sh"):
        yield p


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip().strip('"')
    return fm


def main():
    skill_names = sorted(p.name for p in SKILLS.iterdir() if p.is_dir())
    retired = [l.strip()[6:] for l in (ROOT / "tools/obsolete.txt").read_text().splitlines()
               if l.strip().startswith("skill:")]
    scripts = {p.name for p in (TPL / "scripts").glob("*.py")}

    # 1. frontmatter
    for name in skill_names:
        f = SKILLS / name / "SKILL.md"
        if not f.exists():
            err(SKILLS / name, "thiếu SKILL.md"); continue
        fm = frontmatter(f.read_text(encoding="utf-8"))
        if not fm:
            err(f, "thiếu frontmatter ---"); continue
        if fm.get("name") != name:
            err(f, f"name '{fm.get('name')}' khác tên thư mục '{name}'")
        if not 0 < len(fm.get("description", "")) <= 1024:
            err(f, "description rỗng hoặc > 1024 ký tự")

    for p in text_files():
        t = p.read_text(encoding="utf-8", errors="replace")
        is_obsolete_list = p.name == "obsolete.txt"
        # 2. skill references
        if p.suffix == ".md":
            for ref in re.findall(r"skills? `([a-z0-9-]+)`", t):
                if ref not in skill_names and ref not in NOT_SKILLS:
                    err(p, f"tham chiếu skill không tồn tại: `{ref}`")
        # 3. references/ and scripts/
        if SKILLS in p.parents:
            skill_dir = SKILLS / p.relative_to(SKILLS).parts[0]
            for ref in set(re.findall(r"`(references/[\w.-]+)`", t)):
                if not (skill_dir / ref).exists():
                    err(p, f"không có file {ref}")
        for ref in set(re.findall(r"scripts/([\w-]+\.py)", t)):
            if ref not in scripts and p.parent.name != "tools":
                err(p, f"không có script scripts/{ref}")
        # 4. retired skills
        if not is_obsolete_list and p.name != "README.md":
            for r in retired:
                if re.search(rf"(?<![\w/-]){re.escape(r)}(?![\w-])", t):
                    err(p, f"còn nhắc skill đã bỏ '{r}'")
        # 5. placeholders, secrets, personal paths
        if p.name != "check.py" and p.name != "export_from_project.py":
            for ph in set(re.findall(r"__[A-Z][A-Z_]+__", t)) - PLACEHOLDERS:
                if ph not in {"__file__", "__name__", "__main__"} and p.suffix != ".py":
                    err(p, f"placeholder lạ {ph}")
        if re.search(r"ATATT[0-9A-Za-z_\-=]{20,}|sk-[A-Za-z0-9]{20,}", t):
            err(p, "có vẻ chứa token/API key")
        if re.search(r"/Users/(?!<|you\b)[a-z]", t):
            err(p, "chứa đường dẫn cá nhân /Users/... (dùng __HOME__ / __PROJECT_DIR__)")
        # 6. compile
        if p.suffix == ".py":
            try:
                compile(t, str(p), "exec")
            except SyntaxError as e:
                err(p, f"lỗi cú pháp dòng {e.lineno}: {e.msg}")

    if errors:
        print("\n".join("✘ " + e for e in errors))
        print(f"\n{len(errors)} lỗi")
        sys.exit(1)
    print(f"✔ OK — {len(skill_names)} skill: {', '.join(skill_names)}")


if __name__ == "__main__":
    main()
