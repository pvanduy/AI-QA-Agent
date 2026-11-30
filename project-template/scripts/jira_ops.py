#!/usr/bin/env python3
"""
jira_ops.py — Thao tác Jira cho QA (project MART) qua REST API. Chỉ dùng stdlib, không cần pip.
Thay cho Antigravity (agy + twg-jira).

Credentials (lấy cái đầu tiên tìm thấy):
  --config <file>  |  env JIRA_BASE_URL/JIRA_EMAIL/JIRA_API_TOKEN  |  jira_config.json ở thư mục hiện tại,
  cạnh script, ~/Projects/CLAUDE/jira_config.json, ~/.jira_config.json
  {"base_url": "https://ossworks.atlassian.net", "email": "you@x.io", "api_token": "..."}

Lệnh (chỉ ĐỌC, trừ khi ghi chú GHI):
  check                                kiểm tra token + user hiện tại
  sprints                              sprint active + future trên board
  read KEY [KEY...]                    thông tin gọn: type, status, sprint, parent, children, assignee, QC
  search "JQL" [--max N]
  epics N|active                       KẾ HOẠCH 2 Epic của sprint → bảng review + file plan
  qc-tasks KEY... [--sprint KEY=ID|none] [--default-sprint ID|none]
                                       KẾ HOẠCH 2 task QC cho mỗi ticket → bảng review + file plan
  create --type T --summary S [--description-file F | --description D] [--parent KEY]
         [--assignee me|none|<accountId>] [--qc me|none] [--priority P] [--labels a,b] [--sprint ID|none]
                                       KẾ HOẠCH tạo 1 issue tuỳ ý → bảng review + file plan
  apply jira-out/plan_....json         GHI: tạo đúng các dòng "Sẽ tạo" của plan (kiểm tra trùng lại trước)
  delete KEY --confirm KEY             GHI: xoá vĩnh viễn 1 issue

Mọi lệnh in ra màn hình và lưu vào <project>/jira-out/<lệnh>_<thời gian>.md + jira-out/latest.md
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# ------------------------------------------------------------------ cấu hình team
PROJECT = "MART"
BOARD_ID = 2929
QC_FIELD = "customfield_10654"           # field "QC" (user picker) của MART
EPIC_TEMPLATES = [                        # (summary, từ khoá để bắt tên gần giống)
    ("General Bug Sprint {n}", "bug"),
    ("Automate Testcases Sprint {n}", "automat"),
]
QC_SUFFIXES = ["Create TCs", "Execute TCs"]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.environ.get("JIRA_OPS_OUT", os.path.join(ROOT, "jira-out"))


# ------------------------------------------------------------------ http
class JiraError(Exception):
    pass


def load_config(path=None):
    if not path and all(os.environ.get(k) for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN")):
        cfg = {"base_url": os.environ["JIRA_BASE_URL"], "email": os.environ["JIRA_EMAIL"],
               "api_token": os.environ["JIRA_API_TOKEN"]}
    else:
        cands = [path] if path else [
            os.path.join(os.getcwd(), "jira_config.json"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "jira_config.json"),
            os.path.expanduser("~/Projects/CLAUDE/jira_config.json"),
            os.path.expanduser("~/.jira_config.json")]
        cfg = {}
        for c in cands:
            if c and os.path.isfile(c):
                with open(c, encoding="utf-8") as f:
                    cfg = json.load(f)
                break
    miss = [k for k in ("base_url", "email", "api_token") if not cfg.get(k)]
    if miss:
        sys.exit(f"ERROR: thiếu {miss} trong jira_config.json (xem đầu file script).")
    cfg["base_url"] = cfg["base_url"].rstrip("/")
    return cfg


class Jira:
    def __init__(self, cfg):
        self.base = cfg["base_url"]
        tok = base64.b64encode(f"{cfg['email']}:{cfg['api_token']}".encode()).decode()
        self.h = {"Authorization": f"Basic {tok}", "Accept": "application/json",
                  "Content-Type": "application/json"}
        self._sprint_field = None

    def req(self, method, path, params=None, body=None):
        url = f"{self.base}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(url, data=data, method=method, headers=self.h)
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            hint = {401: "sai email/API token", 403: "không có quyền hoặc IP bị chặn",
                    404: "không tìm thấy hoặc không có quyền xem"}.get(e.code, "HTTP error")
            raise JiraError(f"{e.code} {hint}: {msg}")
        except urllib.error.URLError as e:
            raise JiraError(f"không kết nối được {self.base}: {e.reason}")

    # ---- helpers
    def myself(self):
        return self.req("GET", "/rest/api/3/myself")

    def sprint_field(self):
        if not self._sprint_field:
            for f in self.req("GET", "/rest/api/3/field"):
                if (f.get("schema") or {}).get("custom") == "com.pyxis.greenhopper.jira:gh-sprint":
                    self._sprint_field = f["id"]
                    break
            else:
                raise JiraError("không tìm thấy field Sprint")
        return self._sprint_field

    def issue(self, key, fields=None):
        sf = self.sprint_field()
        fl = fields or ["summary", "status", "issuetype", "project", "parent", "assignee",
                        "subtasks", "issuelinks", QC_FIELD, sf]
        return self.req("GET", f"/rest/api/3/issue/{key}", {"fields": ",".join(fl)})

    def search(self, jql, fields=("summary", "status", "issuetype"), max_results=200):
        out, token = [], None
        while len(out) < max_results:
            body = {"jql": jql, "maxResults": min(100, max_results - len(out)), "fields": list(fields)}
            if token:
                body["nextPageToken"] = token
            res = self.req("POST", "/rest/api/3/search/jql", body=body)
            out += res.get("issues", [])
            token = res.get("nextPageToken")
            if not token or res.get("isLast"):
                break
        return out

    def sprints(self, states="active,future"):
        out, start = [], 0
        while True:
            res = self.req("GET", f"/rest/agile/1.0/board/{BOARD_ID}/sprint",
                           {"state": states, "startAt": start, "maxResults": 50})
            out += res.get("values", [])
            if res.get("isLast", True) or not res.get("values"):
                return out
            start += len(res["values"])

    def subtask_type(self, project):
        res = self.req("GET", f"/rest/api/3/issue/createmeta/{project}/issuetypes")
        for t in res.get("issueTypes", res.get("values", [])):
            if t.get("subtask"):
                return t["name"]
        raise JiraError(f"project {project} không có issue type Sub-task")

    def create(self, fields):
        return self.req("POST", "/rest/api/3/issue", body={"fields": fields})["key"]

    def edit(self, key, fields):
        self.req("PUT", f"/rest/api/3/issue/{key}", body={"fields": fields})

    def add_to_sprint(self, key, sprint_id):
        self.req("POST", f"/rest/agile/1.0/sprint/{sprint_id}/issue", body={"issues": [key]})

    def url(self, key):
        return f"{self.base}/browse/{key}"


# ------------------------------------------------------------------ tiện ích
def norm(s):
    s = re.sub(r"[\u2013\u2014\-]", "-", s or "")
    return re.sub(r"\s+", " ", s).strip().lower()


def acc(u):
    return (u or {}).get("accountId")


def name_of(u):
    return (u or {}).get("displayName", "Unassigned") if u else "Unassigned"


def sprints_of(issue, sf):
    return issue["fields"].get(sf) or []


def pick_sprint(sps):
    if not sps:
        return None
    act = [s for s in sps if s.get("state") == "active"]
    return (act or sorted(sps, key=lambda s: s["id"]))[-1]


def sprint_num(name):
    m = re.search(r"sprint\s*0*(\d+)\b", name or "", re.I)
    return int(m.group(1)) if m else None


def link(j, key):
    return f"[{key}]({j.url(key)})" if key else "—"


def table(headers, rows):
    esc = lambda v: str(v if v not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


class Out:
    def __init__(self, name):
        self.name, self.parts = name, []

    def __call__(self, *s):
        self.parts.append(" ".join(str(x) for x in s))

    def save(self):
        os.makedirs(OUT_DIR, exist_ok=True)
        ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        text = "\n".join(self.parts).rstrip() + "\n"
        print(text)
        for p in (os.path.join(OUT_DIR, f"{self.name}_{ts}.md"), os.path.join(OUT_DIR, "latest.md")):
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
        print(f"(đã lưu: jira-out/{self.name}_{ts}.md và jira-out/latest.md)")


def save_plan(plan):
    os.makedirs(OUT_DIR, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    p = os.path.join(OUT_DIR, f"plan_{plan['kind']}_{ts}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    return os.path.relpath(p, ROOT)


# ------------------------------------------------------------------ read-only
def cmd_check(j, a, o):
    me = j.myself()
    o(f"OK — {j.base} — user: {me.get('displayName')} ({me.get('emailAddress', '')}) accountId={me['accountId']}")
    o(f"Sprint field: {j.sprint_field()}")


def cmd_sprints(j, a, o):
    sps = j.sprints()
    o(f"## Sprint active + future — board {BOARD_ID}\n")
    o(table(["Sprint", "ID", "State", "Start", "End"],
            [[s["name"], s["id"], s["state"], (s.get("startDate") or "")[:10], (s.get("endDate") or "")[:10]]
             for s in sps]))


def cmd_read(j, a, o):
    sf = j.sprint_field()
    rows = []
    for k in a.keys:
        try:
            i = j.issue(k)
        except JiraError as e:
            rows.append([k, "LỖI", str(e)] + [""] * 6)
            continue
        f = i["fields"]
        kids = j.search(f"parent = {k}", max_results=100)
        rows.append([link(j, k), f["issuetype"]["name"], f["summary"], f["status"]["name"],
                     ", ".join(f"{s['name']} ({s['state']}, id {s['id']})" for s in sprints_of(i, sf)) or "(không)",
                     (f.get("parent") or {}).get("key", ""), name_of(f.get("assignee")), name_of(f.get(QC_FIELD)),
                     "; ".join(f"{c['key']} {c['fields']['summary']}" for c in kids)])
    o(table(["Key", "Type", "Summary", "Status", "Sprint", "Parent", "Assignee", "QC", "Children"], rows))


def cmd_search(j, a, o):
    res = j.search(a.jql, ("summary", "status", "issuetype", "assignee"), a.max)
    o(f"JQL: `{a.jql}` — {len(res)} kết quả\n")
    o(table(["Key", "Type", "Summary", "Status", "Assignee"],
            [[link(j, i["key"]), i["fields"]["issuetype"]["name"], i["fields"]["summary"],
              i["fields"]["status"]["name"], name_of(i["fields"].get("assignee"))] for i in res]))


# ------------------------------------------------------------------ epics
def find_epics(j, n):
    """Trả về list epic có 'Sprint n' trong summary (mọi status). Raise nếu search lỗi."""
    seen = {}
    for jql in (f'project = {PROJECT} AND issuetype = Epic AND summary ~ "\\"Sprint {n}\\""',
                f'project = {PROJECT} AND issuetype = Epic AND (summary ~ "Bug" OR summary ~ "Automate") '
                f'ORDER BY created DESC'):
        for i in j.search(jql, ("summary", "status", j.sprint_field()), 300):
            if sprint_num(i["fields"]["summary"]) == n:
                seen[i["key"]] = i
    return list(seen.values())


def classify_epic(summary, keyword, epics, all_templates):
    exact = [e for e in epics if norm(e["fields"]["summary"]) == norm(summary)]
    near = [e for e in epics if keyword in norm(e["fields"]["summary"])
            and norm(e["fields"]["summary"]) not in all_templates]
    return exact, near


def resolve_sprint(j, spec):
    sps = j.sprints("active,future,closed")
    if spec == "active":
        act = [s for s in sps if s["state"] == "active"]
        if len(act) != 1:
            raise JiraError(f"có {len(act)} sprint active — hãy ghi rõ số sprint")
        return act[0]
    n = int(spec)
    m = [s for s in sps if sprint_num(s["name"]) == n]
    if not m:
        raise JiraError(f"không tìm thấy Sprint {n} trên board {BOARD_ID}")
    if len(m) > 1:
        m = [s for s in m if s["state"] != "closed"] or m
    return m[0]


def cmd_epics(j, a, o):
    sp = resolve_sprint(j, a.sprint)
    n = sprint_num(sp["name"])
    epics = find_epics(j, n)
    templates = [(t.format(n=n), kw) for t, kw in EPIC_TEMPLATES]
    all_t = {norm(t) for t, _ in templates}
    rows, plan_rows = [], []
    for idx, (summary, kw) in enumerate(templates, 1):
        exact, near = classify_epic(summary, kw, epics, all_t)
        if len(exact) > 1:
            action, check = "ask", "Có nhiều Epic trùng: " + ", ".join(e["key"] for e in exact)
        elif exact:
            e = exact[0]
            action, check = "skip", f"Đã tồn tại: {e['key']} ({e['fields']['status']['name']})"
        elif near:
            action = "ask"
            check = "Gần giống: " + ", ".join(f"{e['key']} \"{e['fields']['summary']}\"" for e in near)
        else:
            action, check = "create", "Không tìm thấy (đã tìm mọi status)"
        label = {"create": "Sẽ tạo", "skip": "Bỏ qua", "ask": "❓ Hỏi user — không tạo"}[action]
        rows.append([idx, sp["name"], PROJECT, "Epic", summary, f"{sp['name']} (id {sp['id']})", "(trống)",
                     check, label])
        plan_rows.append({"action": action, "summary": summary, "sprint_id": sp["id"],
                          "sprint_name": sp["name"], "existing": exact[0]["key"] if len(exact) == 1 else None})
    o(f"## Review — Epic cho {sp['name']} (id {sp['id']}, {sp['state']})\n")
    o(table(["#", "Sprint", "Project", "Issue type", "Summary", "Sprint field", "Description",
             "Kết quả kiểm tra tồn tại", "Hành động"], rows))
    finish_plan(o, {"kind": "epics", "base_url": j.base, "rows": plan_rows})


def finish_plan(o, plan):
    todo = [r for r in plan["rows"] if r["action"] == "create"]
    o(f"\nSẽ tạo: {len(todo)} · Bỏ qua: {sum(r['action'] == 'skip' for r in plan['rows'])} · "
      f"Cần user quyết: {sum(r['action'] in ('ask', 'need-sprint', 'error') for r in plan['rows'])}")
    if todo:
        p = save_plan(plan)
        o(f"\nPLAN: {p}\nDuyệt xong thì chạy:\n\n    python3 scripts/jira_ops.py apply {p}")
    else:
        o("\nKhông có gì để tạo.")


# ------------------------------------------------------------------ QC tasks
def qc_children(j, key):
    """{suffix: key} của task QC đã có (child hoặc issue link)."""
    found = {}
    items = [(c["key"], c["fields"]["summary"]) for c in j.search(f"parent = {key}", ("summary",), 200)]
    i = j.issue(key, ["subtasks", "issuelinks"])
    items += [(s["key"], s["fields"]["summary"]) for s in i["fields"].get("subtasks") or []]
    for l in i["fields"].get("issuelinks") or []:
        x = l.get("outwardIssue") or l.get("inwardIssue")
        if x:
            items.append((x["key"], x["fields"]["summary"]))
    for k, s in items:
        for suf in QC_SUFFIXES:
            if norm(s).startswith("[qc] ") and norm(s).endswith(norm("- " + suf)):
                found.setdefault(suf, k)
    return found


def cmd_qc(j, a, o):
    keys = list(dict.fromkeys(re.findall(r"[A-Z][A-Z0-9]+-\d+", " ".join(a.keys))))
    overrides = dict(x.split("=", 1) for x in a.sprint or [])
    sf, me = j.sprint_field(), j.myself()
    open_sps = j.sprints()
    sp_by_id = {str(s["id"]): s for s in open_sps}
    rows, plan_rows, idx, need = [], [], 0, []
    sub_cache = {}
    for k in keys:
        try:
            src = j.issue(k)
        except JiraError as e:
            idx += 1
            rows.append([idx, k, "", "", "", "", "", "", "", "", f"LỖI: {e}"])
            plan_rows.append({"action": "error", "source": k})
            continue
        f = src["fields"]
        proj, stype = f["project"]["key"], f["issuetype"]
        if stype.get("subtask"):
            itype, err = None, "ticket gốc là Sub-task — không tạo con được"
        elif stype["name"].lower() == "epic":
            itype, err = "Task", None
        else:
            if proj not in sub_cache:
                sub_cache[proj] = j.subtask_type(proj)
            itype, err = sub_cache[proj], None
        is_sub = itype and itype != "Task"
        # sprint
        sp_txt, sp_id, sp_name = "", None, None
        if is_sub:
            sp_txt = "theo parent"
        else:
            s = pick_sprint(sprints_of(src, sf))
            ov = overrides.get(k, a.default_sprint)
            if s:
                sp_id, sp_name, sp_txt = s["id"], s["name"], f"{s['name']} (theo ticket gốc)"
            elif ov and ov.lower() == "none":
                sp_txt = "Không gán sprint (user chọn)"
            elif ov:
                s2 = sp_by_id.get(str(ov))
                sp_id, sp_name = int(ov), (s2 or {}).get("name", f"id {ov}")
                sp_txt = f"{sp_name} (user chọn)"
            else:
                sp_txt = "❓ Cần user chọn"
                need.append(k)
        existing = qc_children(j, k) if not err else {}
        for suf in QC_SUFFIXES:
            idx += 1
            summary = f"[QC] {f['summary']} - {suf}"
            if err:
                action, label = "error", f"LỖI: {err}"
            elif suf in existing:
                action, label = "skip", f"Đã có {existing[suf]} – bỏ qua"
            elif sp_txt.startswith("❓"):
                action, label = "need-sprint", "Chờ user chọn sprint"
            else:
                action, label = "create", "Sẽ tạo"
            rows.append([idx, k, f["summary"], proj, itype or "—", summary, f"child of {k}",
                         f"{me['displayName']} (me)", f"{me['displayName']} (me)", sp_txt, label])
            plan_rows.append({"action": action, "source": k, "suffix": suf, "project": proj,
                              "issuetype": itype, "summary": summary, "parent": k,
                              "account_id": me["accountId"], "sprint_id": sp_id, "sprint_name": sp_name,
                              "existing": existing.get(suf)})
    o("## Review — task QC\n")
    o(table(["#", "Ticket gốc", "Title ticket gốc", "Project", "Issue type", "Summary sẽ tạo", "Parent",
             "Assignee", "QC", "Sprint", "Hành động"], rows))
    if need:
        o(f"\n❓ Ticket chưa có sprint: {', '.join(need)}. Sprint đang mở:\n")
        o(table(["Sprint", "ID", "State"], [[s["name"], s["id"], s["state"]] for s in open_sps]))
        o("\nChạy lại kèm `--sprint KEY=<id>` (hoặc `KEY=none`), hoặc `--default-sprint <id|none>` cho tất cả.")
    finish_plan(o, {"kind": "qc", "base_url": j.base, "rows": plan_rows})


# ------------------------------------------------------------------ create (issue tuỳ ý)
def text_to_adf(text):
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    content = []
    for p in paras:
        lines, inl = p.split("\n"), []
        for n, line in enumerate(lines):
            if n:
                inl.append({"type": "hardBreak"})
            if line:
                inl.append({"type": "text", "text": line})
        content.append({"type": "paragraph", "content": inl})
    return {"type": "doc", "version": 1, "content": content}


def resolve_user(spec, me):
    if not spec or spec == "none":
        return None, "(không)"
    if spec == "me":
        return me["accountId"], f"{me['displayName']} (me)"
    return spec, spec


def cmd_create(j, a, o):
    me = j.myself()
    desc = a.description or ""
    if a.description_file:
        with open(a.description_file, encoding="utf-8") as f:
            desc = f.read()
    proj = a.project
    parent_txt, err = "—", None
    if a.parent:
        try:
            pi = j.issue(a.parent, ["summary", "project", "issuetype"])
            proj = pi["fields"]["project"]["key"]
            parent_txt = f"{a.parent} – {pi['fields']['summary']}"
        except JiraError as e:
            err = f"parent: {e}"
    dup = []
    if not err:
        try:
            esc = " ".join(re.findall(r"\w+", a.summary))
            dup = [i for i in j.search(f'project = {proj} AND summary ~ "\\"{esc}\\""', ("summary", "status"), 50)
                   if norm(i["fields"]["summary"]) == norm(a.summary)]
        except JiraError as e:
            err = f"kiểm tra trùng lỗi: {e}"
    acc_id, acc_txt = resolve_user(a.assignee, me)
    qc_id, qc_txt = resolve_user(a.qc, me)
    sprint_id = None if (not a.sprint or a.sprint == "none") else int(a.sprint)
    if err:
        action, label = "error", f"LỖI: {err}"
    elif dup:
        action, label = "ask", "❓ Đã có issue cùng summary: " + ", ".join(
            f"{i['key']} ({i['fields']['status']['name']})" for i in dup)
    else:
        action, label = "create", "Sẽ tạo"
    o("## Review — tạo issue\n")
    o(table(["Project", "Issue type", "Summary", "Parent", "Assignee", "QC", "Priority", "Labels", "Sprint",
             "Description", "Hành động"],
            [[proj, a.type, a.summary, parent_txt, acc_txt, qc_txt, a.priority or "(mặc định)",
              a.labels or "—", a.sprint or "(không)", f"{len(desc)} ký tự" if desc else "(trống)", label]]))
    if desc:
        o("\n### Description\n\n" + desc.strip())
    finish_plan(o, {"kind": "create", "base_url": j.base, "rows": [{
        "action": action, "project": proj, "issuetype": a.type, "summary": a.summary, "parent": a.parent,
        "description": desc, "assignee": acc_id, "qc": qc_id, "priority": a.priority,
        "labels": [x.strip() for x in (a.labels or "").split(",") if x.strip()], "sprint_id": sprint_id}]})


def apply_create(j, todo, o):
    sf, rows = j.sprint_field(), []
    for r in todo:
        try:
            esc = " ".join(re.findall(r"\w+", r["summary"]))
            dup = [i for i in j.search(f'project = {r["project"]} AND summary ~ "\\"{esc}\\""', ("summary",), 50)
                   if norm(i["fields"]["summary"]) == norm(r["summary"])]
        except JiraError as e:
            rows.append([r["summary"], "—", "", "", "", "", f"Kiểm tra trùng lỗi: {e} — không tạo", "❌"])
            continue
        if dup:
            rows.append([r["summary"], link(j, dup[0]["key"]), "", "", "", "", "Đã có (bỏ qua)", "✅"])
            continue
        fields = {"project": {"key": r["project"]}, "issuetype": {"name": r["issuetype"]}, "summary": r["summary"]}
        if r.get("parent"):
            fields["parent"] = {"key": r["parent"]}
        if r.get("description"):
            fields["description"] = text_to_adf(r["description"])
        if r.get("priority"):
            fields["priority"] = {"name": r["priority"]}
        if r.get("labels"):
            fields["labels"] = r["labels"]
        try:
            key = j.create(fields)
        except JiraError as e:
            rows.append([r["summary"], "—", "", "", "", "", f"Lỗi tạo: {e}", "❌"])
            continue
        errs = []
        for label, fid, val in (("assignee", "assignee", r.get("assignee")), ("QC", QC_FIELD, r.get("qc"))):
            if val:
                try:
                    j.edit(key, {fid: {"accountId": val}})
                except JiraError as e:
                    errs.append(f"{label}: {e}")
        set_sprint(j, key, r.get("sprint_id"), errs)
        i = j.issue(key)
        f = i["fields"]
        sps = sprints_of(i, sf)
        checks = {"summary": f["summary"] == r["summary"] and "\\" not in f["summary"],
                  "type": f["issuetype"]["name"] == r["issuetype"],
                  "parent": (f.get("parent") or {}).get("key") == r.get("parent") if r.get("parent") else True,
                  "assignee": acc(f.get("assignee")) == r["assignee"] if r.get("assignee") else True,
                  "QC": acc(f.get(QC_FIELD)) == r["qc"] if r.get("qc") else True,
                  "sprint": r["sprint_id"] in [s["id"] for s in sps] if r.get("sprint_id") else True}
        bad = [k for k, v in checks.items() if not v]
        rows.append([r["summary"], link(j, key), f["issuetype"]["name"], (f.get("parent") or {}).get("key", "—"),
                     name_of(f.get("assignee")), ", ".join(s["name"] for s in sps) or "(không)",
                     "Tạo mới" + ("; " + "; ".join(errs) if errs else ""), "✅" if not bad else "❌ " + ", ".join(bad)])
    o(table(["Summary", "Key (link)", "Type", "Parent", "Assignee", "Sprint", "Kết quả", "Xác minh"], rows))


# ------------------------------------------------------------------ apply
def cmd_apply(j, a, o):
    with open(a.plan if os.path.isabs(a.plan) else os.path.join(os.getcwd(), a.plan), encoding="utf-8") as f:
        plan = json.load(f)
    if plan.get("base_url") != j.base:
        raise JiraError(f"plan dành cho {plan.get('base_url')}, config đang trỏ {j.base}")
    todo = [r for r in plan["rows"] if r["action"] == "create"]
    o(f"## Kết quả apply — {a.plan}\n")
    {"epics": apply_epics, "qc": apply_qc, "create": apply_create}[plan["kind"]](j, todo, o)


def set_sprint(j, key, sid, errs):
    if sid:
        try:
            j.add_to_sprint(key, sid)
        except JiraError as e:
            errs.append(f"sprint: {e}")


def apply_epics(j, todo, o):
    sf, rows = j.sprint_field(), []
    cache = {}
    for r in todo:
        n = sprint_num(r["summary"])
        try:
            if n not in cache:
                cache[n] = find_epics(j, n)
            exact = [e for e in cache[n] if norm(e["fields"]["summary"]) == norm(r["summary"])]
        except JiraError as e:
            rows.append([r["sprint_name"], r["summary"], "—", "", "", f"SEARCH-FAILED: {e} — không tạo", "❌"])
            continue
        if exact:
            rows.append([r["sprint_name"], r["summary"], link(j, exact[0]["key"]), "Epic", "", "Đã có (bỏ qua)", "✅"])
            continue
        errs = []
        try:
            key = j.create({"project": {"key": PROJECT}, "issuetype": {"name": "Epic"}, "summary": r["summary"]})
        except JiraError as e:
            rows.append([r["sprint_name"], r["summary"], "—", "", "", f"Lỗi tạo: {e}", "❌"])
            continue
        set_sprint(j, key, r["sprint_id"], errs)
        i = j.issue(key)
        f = i["fields"]
        sp = ", ".join(s["name"] for s in sprints_of(i, sf)) or "(không)"
        okv = (f["issuetype"]["name"] == "Epic" and f["summary"] == r["summary"] and "\\" not in f["summary"]
               and r["sprint_id"] in [s["id"] for s in sprints_of(i, sf)])
        rows.append([r["sprint_name"], r["summary"], link(j, key), f["issuetype"]["name"], sp,
                     "Tạo mới" + ("; " + "; ".join(errs) if errs else ""), "✅" if okv else "❌"])
    o(table(["Sprint", "Epic", "Key (link)", "Issue type", "Sprint field", "Kết quả", "Xác minh"], rows))


def apply_qc(j, todo, o):
    sf, rows, cache = j.sprint_field(), [], {}
    for r in todo:
        p = r["parent"]
        try:
            if p not in cache:
                cache[p] = qc_children(j, p)
        except JiraError as e:
            rows.append([p, r["summary"], "—", "", "", "", "", f"Kiểm tra trùng lỗi: {e} — không tạo", "❌"])
            continue
        if r["suffix"] in cache[p]:
            k = cache[p][r["suffix"]]
            rows.append([p, r["summary"], link(j, k), "", "", "", "", "Đã có (bỏ qua)", "✅"])
            continue
        try:
            key = j.create({"project": {"key": r["project"]}, "issuetype": {"name": r["issuetype"]},
                            "summary": r["summary"], "parent": {"key": p}})
        except JiraError as e:
            rows.append([p, r["summary"], "—", "", "", "", "", f"Lỗi tạo: {e}", "❌"])
            continue
        cache[p][r["suffix"]] = key
        errs = []
        for label, fields in (("assignee", {"assignee": {"accountId": r["account_id"]}}),
                              ("QC", {QC_FIELD: {"accountId": r["account_id"]}})):
            try:
                j.edit(key, fields)
            except JiraError as e:
                errs.append(f"{label}: {e}")
        set_sprint(j, key, r["sprint_id"], errs)
        i = j.issue(key)
        f = i["fields"]
        sps = sprints_of(i, sf)
        checks = {"summary": f["summary"] == r["summary"] and "\\" not in f["summary"],
                  "parent": (f.get("parent") or {}).get("key") == p,
                  "assignee": acc(f.get("assignee")) == r["account_id"],
                  "QC": acc(f.get(QC_FIELD)) == r["account_id"],
                  "sprint": (r["sprint_id"] in [s["id"] for s in sps]) if r["sprint_id"] else True}
        bad = [k for k, v in checks.items() if not v]
        rows.append([p, r["summary"], link(j, key), (f.get("parent") or {}).get("key", "—"),
                     name_of(f.get("assignee")), name_of(f.get(QC_FIELD)),
                     ", ".join(s["name"] for s in sps) or ("theo parent" if r["issuetype"] != "Task" else "(không)"),
                     "Tạo mới" + ("; " + "; ".join(errs) if errs else ""),
                     "✅" if not bad else "❌ " + ", ".join(bad)])
    o(table(["Ticket gốc", "Task", "Key (link)", "Parent", "Assignee", "QC", "Sprint", "Kết quả", "Xác minh"], rows))


# ------------------------------------------------------------------ delete
def cmd_delete(j, a, o):
    if a.confirm != a.key:
        raise JiraError(f"cần --confirm {a.key} để xoá")
    i = j.issue(a.key)
    o(f"Xoá {a.key} – {i['fields']['summary']} ({i['fields']['status']['name']})")
    j.req("DELETE", f"/rest/api/3/issue/{a.key}")
    try:
        j.issue(a.key, ["summary"])
        o("❌ Issue vẫn còn sau khi xoá")
    except JiraError:
        o(f"DELETED {a.key}")


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("sprints")
    p = sub.add_parser("read"); p.add_argument("keys", nargs="+")
    p = sub.add_parser("search"); p.add_argument("jql"); p.add_argument("--max", type=int, default=50)
    p = sub.add_parser("epics"); p.add_argument("sprint", help="số sprint hoặc 'active'")
    p = sub.add_parser("qc-tasks"); p.add_argument("keys", nargs="+")
    p.add_argument("--sprint", action="append", help="KEY=<sprint id|none> cho ticket gốc không có sprint")
    p.add_argument("--default-sprint", help="<sprint id|none> cho mọi ticket gốc không có sprint")
    p = sub.add_parser("create")
    p.add_argument("--type", required=True); p.add_argument("--summary", required=True)
    p.add_argument("--project", default=PROJECT); p.add_argument("--parent")
    p.add_argument("--description"); p.add_argument("--description-file")
    p.add_argument("--assignee", default="me"); p.add_argument("--qc", default="none")
    p.add_argument("--priority"); p.add_argument("--labels"); p.add_argument("--sprint")
    p = sub.add_parser("apply"); p.add_argument("plan")
    p = sub.add_parser("delete"); p.add_argument("key"); p.add_argument("--confirm", required=True)
    a = ap.parse_args()
    j = Jira(load_config(a.config))
    fn = {"check": cmd_check, "sprints": cmd_sprints, "read": cmd_read, "search": cmd_search,
          "epics": cmd_epics, "qc-tasks": cmd_qc, "create": cmd_create, "apply": cmd_apply, "delete": cmd_delete}[a.cmd]
    o = Out(a.cmd)
    try:
        fn(j, a, o)
    except JiraError as e:
        o(f"ERROR: {e}")
        o.save()
        sys.exit(1)
    o.save()


if __name__ == "__main__":
    main()
