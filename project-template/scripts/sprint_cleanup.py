#!/usr/bin/env python3
"""
sprint_cleanup.py — Dọn file không còn cần sau khi start new sprint. Chỉ dùng stdlib.

Hai bước (luôn chạy plan trước, review, rồi mới apply):
  plan  --keep KEY [KEY...] [--sprint N]
        Liệt kê file/thư mục SẼ XOÁ, in bảng review, lưu .sprint-cleanup-plan.json. Không xoá gì.
  apply --confirm
        Xoá VĨNH VIỄN đúng các mục trong .sprint-cleanup-plan.json (mục nào đã biến mất thì bỏ qua).

Quy tắc chọn file xoá:
  1. tickets/<KEY>/      — KEY không nằm trong --keep (ticket của sprint mới) → xoá cả thư mục
  2. jira-out/*          — mọi file trừ latest.md (log check/read/search..., plan_*.json đã apply)
  3. .DS_Store           — ở mọi nơi trong project
Không bao giờ đụng: scripts/ guidelines/ templates/ setup/ 00-index/ .agents/ CLAUDE.md GEMINI.md jira_config.json
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, ".sprint-cleanup-plan.json")
KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
PROTECTED_TOP = {"scripts", "skills", "guidelines", "templates", "setup", "00-index", "claude",
                 ".agents", "CLAUDE.md", "GEMINI.md", "jira_config.json", ".git"}


def size_of(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for d, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return total


def count_files(path):
    return 1 if os.path.isfile(path) else sum(len(f) for _, _, f in os.walk(path))


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def safe(rel):
    """Đường dẫn phải nằm trong ROOT và không thuộc vùng được bảo vệ."""
    full = os.path.realpath(os.path.join(ROOT, rel))
    if not full.startswith(os.path.realpath(ROOT) + os.sep):
        return False
    top = rel.split("/")[0]
    if top in PROTECTED_TOP and os.path.basename(rel) != ".DS_Store":
        return False
    return True


def collect(keep):
    items = []  # (rel, reason)
    tdir = os.path.join(ROOT, "tickets")
    kept = []
    if os.path.isdir(tdir):
        for name in sorted(os.listdir(tdir)):
            p = os.path.join(tdir, name)
            if not os.path.isdir(p) or not KEY_RE.match(name):
                continue
            if name in keep:
                kept.append(name)
            else:
                items.append((f"tickets/{name}", "ticket không thuộc sprint mới"))
    jdir = os.path.join(ROOT, "jira-out")
    if os.path.isdir(jdir):
        for name in sorted(os.listdir(jdir)):
            if name in ("latest.md",):
                continue
            items.append((f"jira-out/{name}", "log/plan cũ của jira_ops.py"))
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x != ".git"]
        if ".DS_Store" in files:
            rel = os.path.relpath(os.path.join(d, ".DS_Store"), ROOT)
            if not any(rel.startswith(i[0] + "/") for i in items):
                items.append((rel, "file rác macOS"))
    return [i for i in items if safe(i[0])], kept


def cmd_plan(a):
    keep = {k.strip().upper() for k in a.keep if k.strip()}
    bad = [k for k in keep if not KEY_RE.match(k)]
    if bad:
        sys.exit(f"Key không hợp lệ: {', '.join(bad)}")
    items, kept = collect(keep)
    rows, total = [], 0
    for rel, reason in items:
        p = os.path.join(ROOT, rel)
        s = size_of(p)
        total += s
        mtime = dt.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d")
        rows.append({"path": rel, "reason": reason, "files": count_files(p), "size": s, "mtime": mtime})
    plan = {"created": dt.datetime.now().isoformat(timespec="seconds"), "sprint": a.sprint,
            "keep": sorted(keep), "items": rows}
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    title = f"Sprint {a.sprint}" if a.sprint else "sprint mới"
    print(f"## Kế hoạch dọn file — {title}\n")
    print(f"Giữ lại tickets/: {', '.join(kept) if kept else '(không có)'}")
    missing = sorted(keep - set(kept))
    if missing:
        print(f"Ticket sprint mới chưa có thư mục (bình thường): {', '.join(missing)}")
    print()
    if not rows:
        print("Không có gì cần dọn.")
        return
    print("| # | Sẽ XOÁ | Lý do | Số file | Dung lượng | Sửa lần cuối |")
    print("|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        print(f"| {i} | `{r['path']}` | {r['reason']} | {r['files']} | {human(r['size'])} | {r['mtime']} |")
    print(f"\nTổng: {len(rows)} mục, {sum(r['files'] for r in rows)} file, {human(total)}. "
          f"Xoá là VĨNH VIỄN (không vào Thùng rác).")
    print("(đã lưu .sprint-cleanup-plan.json — chạy `apply --confirm` sau khi duyệt)")


def cmd_apply(a):
    if not a.confirm:
        sys.exit("Thiếu --confirm. Không xoá gì.")
    if not os.path.exists(PLAN):
        sys.exit("Chưa có .sprint-cleanup-plan.json — chạy `plan` trước.")
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    done, skipped, errors = [], [], []
    for r in plan["items"]:
        rel = r["path"]
        p = os.path.join(ROOT, rel)
        if not safe(rel):
            errors.append((rel, "đường dẫn không an toàn — bỏ qua"))
            continue
        if not os.path.lexists(p):
            skipped.append(rel)
            continue
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            done.append(rel)
        except OSError as e:
            errors.append((rel, str(e)))
    print("## Kết quả dọn file\n")
    print("| Mục | Kết quả |\n|---|---|")
    for rel in done:
        print(f"| `{rel}` | Đã xoá |")
    for rel in skipped:
        print(f"| `{rel}` | Không còn — bỏ qua |")
    for rel, e in errors:
        print(f"| `{rel}` | LỖI: {e} |")
    if not errors:
        os.remove(PLAN)
    else:
        print("\nCòn lỗi → giữ lại .sprint-cleanup-plan.json để chạy lại `apply --confirm`.")
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--keep", nargs="*", default=[], help="ticket key của sprint mới (giữ lại tickets/<KEY>/)")
    p.add_argument("--sprint", help="số sprint mới (chỉ để ghi vào báo cáo)")
    p.set_defaults(func=cmd_plan)
    q = sub.add_parser("apply")
    q.add_argument("--confirm", action="store_true")
    q.set_defaults(func=cmd_apply)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
