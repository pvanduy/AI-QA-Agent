#!/usr/bin/env python3
"""Kiểm tra CSV test case theo guidelines/testcase-generation-prompt.txt.

Dùng:
  python3 scripts/validate_testcases_csv.py <file.csv>          # chỉ kiểm tra
  python3 scripts/validate_testcases_csv.py <file.csv> --fix    # ghi lại: bọc " mọi cell, đổi \\n chữ thành xuống dòng thật

Exit code 0 = không có lỗi (có thể có cảnh báo), 1 = có lỗi.
"""
import csv, io, re, sys
from collections import Counter

HEADER = ["Test Case ID", "Requirement ID", "Type", "Scenario", "Test Data", "Test Steps",
          "Actual Result", "Expect Result", "Severity", "Tags", "Automation Candidate",
          "Status", "Owner", "Note"]
TYPES = ["Functional", "Negative", "Boundary", "Edge cases", "Error Handling",
         "Permission", "Integration", "UI/UX"]
SEVERITY = {"Critical", "High", "Medium", "Low"}
TAGS = {"Smoke", "Regression", "Sanity"}
AUTO = {"Manual", "Automation"}
STATUS = {"In-Test", "Done", "N/A"}


def to_csv(rows):
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    path, fix = sys.argv[1], "--fix" in sys.argv[2:]
    raw = open(path, encoding="utf-8-sig", newline="").read()
    rows = list(csv.reader(io.StringIO(raw)))
    rows = [r for r in rows if any(c.strip() for c in r)]
    errors, warns = [], []

    if not rows or rows[0] != HEADER:
        errors.append(f"Header sai. Cần: {','.join(HEADER)}")
    body = rows[1:]

    if fix:
        fixed = [rows[0]] + [[c.replace("\\n", "\n") if i == 5 else c for i, c in enumerate(r)] for r in body]
        open(path, "w", encoding="utf-8", newline="").write(to_csv(fixed))
        raw = open(path, encoding="utf-8", newline="").read()
        rows = list(csv.reader(io.StringIO(raw))); body = rows[1:]
        print("Đã ghi lại file (QUOTE_ALL).")

    if raw.replace("\r\n", "\n").rstrip("\n") != to_csv(rows).rstrip("\n"):
        errors.append("Có cell không bọc dấu \" (hoặc escape sai). Chạy lại với --fix.")

    ids, types = [], Counter()
    for n, r in enumerate(body, start=2):
        tag = f"Dòng {n}"
        if len(r) != len(HEADER):
            errors.append(f"{tag}: có {len(r)} cột, cần {len(HEADER)}"); continue
        d = dict(zip(HEADER, r)); tc = d["Test Case ID"]; tag = f"{tag} ({tc})"
        ids.append(tc)
        if not re.fullmatch(r"TC_\d{3,}", tc): errors.append(f"{tag}: Test Case ID phải dạng TC_XXX")
        rid = d["Requirement ID"]
        if not (re.fullmatch(r"AC\.\d{2,}", rid) or rid.strip() == ""):
            errors.append(f"{tag}: Requirement ID '{rid}' phải là AC.xx hoặc ' '")
        if d["Type"] not in TYPES: errors.append(f"{tag}: Type '{d['Type']}' không hợp lệ")
        types[d["Type"]] += 1
        steps = d["Test Steps"]
        if "\\n" in steps: errors.append(f"{tag}: Test Steps chứa chữ \\n (phải xuống dòng thật)")
        if " | " in steps: errors.append(f"{tag}: Test Steps dùng ' | ' thay vì xuống dòng")
        lines = [l for l in steps.splitlines() if l.strip()]
        for i, l in enumerate(lines, start=1):
            if not l.startswith(f"Step{i}. "):
                errors.append(f"{tag}: bước {i} phải bắt đầu 'Step{i}. ' — đang là '{l[:30]}'"); break
        if not lines: errors.append(f"{tag}: Test Steps trống")
        for col in HEADER:
            if col != "Test Steps" and ("\n" in d[col] or "\r" in d[col]):
                errors.append(f"{tag}: cột '{col}' có xuống dòng")
        if d["Actual Result"] != "N/A": warns.append(f"{tag}: Actual Result nên là N/A khi mới sinh")
        if d["Severity"] not in SEVERITY: errors.append(f"{tag}: Severity '{d['Severity']}' không hợp lệ")
        if not {t.strip() for t in re.split(r"[,/]", d["Tags"]) if t.strip()} <= TAGS or not d["Tags"].strip():
            errors.append(f"{tag}: Tags '{d['Tags']}' không hợp lệ")
        if d["Automation Candidate"] not in AUTO: errors.append(f"{tag}: Automation Candidate '{d['Automation Candidate']}' không hợp lệ")
        if d["Status"] not in STATUS: warns.append(f"{tag}: Status '{d['Status']}' ngoài In-Test/Done/N/A")
        if d["Owner"] != "__QC_NAME__": errors.append(f"{tag}: Owner phải là __QC_NAME__")
        if rid.strip() == "" and "General risk" not in d["Note"] and "Rủi ro chung" not in d["Note"]:
            warns.append(f"{tag}: Requirement ID trống nhưng Note không ghi 'General risk' — kiểm tra lại có phải Scope/Constraint không")
        if ";" in d["Expect Result"]:
            warns.append(f"{tag}: Expect Result có ';' — kiểm tra có đang gộp 2 hành vi (quy tắc D.2)")

    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup: errors.append(f"Trùng Test Case ID: {', '.join(dup)}")
    exp = [f"TC_{i:03d}" for i in range(1, len(ids) + 1)]
    if ids and ids != exp: warns.append("Test Case ID không liên tục từ TC_001")

    print(f"File: {path}\nSố test case: {len(body)}")
    print("Theo Type: " + ", ".join(f"{t} {types[t]}" for t in TYPES if types[t]))
    print(f"Có [NEEDS CLARIFICATION]: {sum(('[NEEDS CLARIFICATION]' in r[13] or '[CẦN LÀM RÕ]' in r[13]) for r in body if len(r) == 14)}")
    for e in errors: print("LỖI   " + e)
    for w in warns: print("C.BÁO " + w)
    print("KẾT QUẢ: " + ("OK" if not errors else f"{len(errors)} lỗi"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
