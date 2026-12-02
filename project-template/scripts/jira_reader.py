#!/usr/bin/env python3
"""
jira_reader.py - Read Jira Cloud tickets via REST API (stdlib only, no pip install).

Credentials (first match wins):
  1. --config <file.json>
  2. jira_config.json in current dir, next to this script, ~/Projects/CLAUDE/, or ~/.jira_config.json
     {"base_url": "https://ossworks.atlassian.net", "email": "you@x.io", "api_token": "..."}
  3. Env vars (fallback only, when no config file has a token): JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN

Create API token: https://id.atlassian.com/manage-profile/security/api-tokens

Usage:
  python3 jira_reader.py MART-3129                       # markdown to stdout
  python3 jira_reader.py MART-3129 MART-3124 -o out_dir  # one .md per issue
  python3 jira_reader.py MART-3129 --format json
  python3 jira_reader.py --jql "parent = MART-3100" --max 50
  python3 jira_reader.py MART-3129 --download-attachments -o out_dir
  python3 jira_reader.py --check                         # test credentials
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ISSUE_FIELDS = "*all"  # includes custom fields such as Acceptance Criteria


# ---------------------------------------------------------------- config / http
TEAM_CONFIG = os.path.expanduser("~/Projects/CLAUDE/jira_config.json")


def load_config(path=None):
    """--config > jira_config.json (cwd, script dir, ~/Projects/CLAUDE, ~) > env JIRA_*.

    Config files win over env vars so leftover JIRA_* variables in a Terminal can't cause 401s.
    """
    cfg = {}
    candidates = [path] if path else [
        os.path.join(os.getcwd(), "jira_config.json"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "jira_config.json"),
        TEAM_CONFIG,
        os.path.expanduser("~/.jira_config.json"),
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            with open(c, encoding="utf-8") as f:
                cfg = json.load(f)
            if all(cfg.get(k) for k in ("base_url", "email", "api_token")):
                break
    if not path and not all(cfg.get(k) for k in ("email", "api_token")) and \
            all(os.environ.get(k) for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN")):
        cfg = {"base_url": os.environ["JIRA_BASE_URL"], "email": os.environ["JIRA_EMAIL"],
               "api_token": os.environ["JIRA_API_TOKEN"]}
    missing = [k for k in ("base_url", "email", "api_token") if not cfg.get(k)]
    if missing:
        sys.exit(f"ERROR: missing Jira credentials {missing}. Fill in {TEAM_CONFIG} "
                 f"(see script header).")
    cfg["base_url"] = cfg["base_url"].rstrip("/")
    return cfg


class Jira:
    def __init__(self, cfg):
        self.base = cfg["base_url"]
        tok = base64.b64encode(f"{cfg['email']}:{cfg['api_token']}".encode()).decode()
        self.headers = {"Authorization": f"Basic {tok}", "Accept": "application/json",
                        "Content-Type": "application/json"}

    def _req(self, method, path, params=None, body=None, raw=False):
        url = path if path.startswith("http") else f"{self.base}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=self.headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                content = r.read()
                return content if raw else json.loads(content or b"{}")
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            hints = {401: "bad email/API token", 403: "no permission or IP not allowlisted",
                     404: "issue not found or no access"}
            sys.exit(f"ERROR {e.code} ({hints.get(e.code, 'HTTP error')}): {msg}")
        except urllib.error.URLError as e:
            sys.exit(f"ERROR: cannot reach {self.base}: {e.reason}")

    def myself(self):
        return self._req("GET", "/rest/api/3/myself")

    def issue(self, key):
        return self._req("GET", f"/rest/api/3/issue/{key}",
                         {"fields": ISSUE_FIELDS, "expand": "names"})

    def remote_links(self, key):
        return self._req("GET", f"/rest/api/3/issue/{key}/remotelink")

    def search(self, jql, max_results=50):
        out, token = [], None
        while len(out) < max_results:
            body = {"jql": jql, "maxResults": min(100, max_results - len(out)),
                    "fields": ["summary", "status", "issuetype", "assignee", "priority"]}
            if token:
                body["nextPageToken"] = token
            res = self._req("POST", "/rest/api/3/search/jql", body=body)
            out += res.get("issues", [])
            token = res.get("nextPageToken")
            if not token or res.get("isLast"):
                break
        return out

    def download(self, url):
        return self._req("GET", url, raw=True)


# ---------------------------------------------------------------- ADF -> markdown
def adf_to_md(node, depth=0):
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(adf_to_md(n, depth) for n in node)
    t, c = node.get("type"), node.get("content", [])
    a = node.get("attrs", {}) or {}
    inner = lambda: "".join(adf_to_md(n, depth) for n in c)
    if t == "text":
        s = node.get("text", "")
        for m in node.get("marks", []) or []:
            mt = m.get("type")
            if mt == "strong": s = f"**{s}**"
            elif mt == "em": s = f"*{s}*"
            elif mt == "code": s = f"`{s}`"
            elif mt == "strike": s = f"~~{s}~~"
            elif mt == "link": s = f"[{s}]({m.get('attrs', {}).get('href', '')})"
        return s
    if t == "doc": return inner().strip() + "\n"
    if t == "paragraph": return inner() + "\n\n"
    if t == "heading": return "#" * a.get("level", 1) + " " + inner() + "\n\n"
    if t == "hardBreak": return "\n"
    if t == "rule": return "---\n\n"
    if t in ("bulletList", "orderedList"):
        lines = []
        for i, li in enumerate(c, 1):
            prefix = f"{i}." if t == "orderedList" else "-"
            body = "".join(adf_to_md(x, depth + 1) for x in li.get("content", [])).strip()
            lines.append("  " * depth + f"{prefix} {body}")
        return "\n".join(lines) + ("\n\n" if depth == 0 else "\n")
    if t == "taskList":
        return "".join(("- [x] " if i.get("attrs", {}).get("state") == "DONE" else "- [ ] ")
                       + adf_to_md(i.get("content", []), depth).strip() + "\n" for i in c) + "\n"
    if t == "codeBlock": return f"```{a.get('language', '')}\n{inner()}\n```\n\n"
    if t == "blockquote": return "".join("> " + l + "\n" for l in inner().strip().split("\n")) + "\n"
    if t in ("panel", "expand", "nestedExpand"):
        title = a.get("title") or a.get("panelType", "")
        return (f"**[{title}]**\n" if title else "") + inner()
    if t == "table":
        rows = []
        for r in c:
            cells = [adf_to_md(cell.get("content", []), depth).strip().replace("\n", "<br>").replace("|", "\\|")
                     for cell in r.get("content", [])]
            rows.append("| " + " | ".join(cells) + " |")
        if rows:
            ncol = rows[0].count(" | ") + 1
            rows.insert(1, "|" + "---|" * ncol)
        return "\n".join(rows) + "\n\n"
    if t == "mention": return a.get("text") or "@user"
    if t == "emoji": return a.get("text") or a.get("shortName", "")
    if t == "inlineCard" or t == "blockCard": return a.get("url", "")
    if t == "status": return f"[{a.get('text', '')}]"
    if t == "date": return a.get("timestamp", "")
    if t in ("mediaSingle", "mediaGroup", "media"):
        return f"[media: {a.get('alt') or a.get('id', '')}]\n" if t == "media" else inner()
    return inner()


# ---------------------------------------------------------------- formatting
def name(x):
    return (x or {}).get("displayName") or (x or {}).get("name") or "-"


def issue_to_md(iss, remote=None):
    f, key = iss["fields"], iss["key"]
    names = iss.get("names", {})
    L = [f"# {key}: {f.get('summary', '')}", ""]
    L += [f"- **Type:** {name(f.get('issuetype'))}", f"- **Status:** {name(f.get('status'))}",
          f"- **Priority:** {name(f.get('priority'))}", f"- **Assignee:** {name(f.get('assignee'))}",
          f"- **Reporter:** {name(f.get('reporter'))}", f"- **Created/Updated:** {f.get('created')} / {f.get('updated')}"]
    if f.get("labels"): L.append(f"- **Labels:** {', '.join(f['labels'])}")
    if f.get("components"): L.append(f"- **Components:** {', '.join(name(x) for x in f['components'])}")
    if f.get("fixVersions"): L.append(f"- **Fix versions:** {', '.join(name(x) for x in f['fixVersions'])}")
    if f.get("parent"): L.append(f"- **Parent:** {f['parent']['key']} {f['parent']['fields'].get('summary', '')}")
    L += ["", "## Description", "", adf_to_md(f.get("description")) or "_(empty)_"]

    # Custom rich-text fields (e.g. Acceptance Criteria) if any were returned
    for fid, val in f.items():
        if fid.startswith("customfield_") and isinstance(val, dict) and val.get("type") == "doc":
            L += [f"## {names.get(fid, fid)}", "", adf_to_md(val)]

    if f.get("subtasks"):
        L += ["## Sub-tasks", ""] + [f"- {s['key']} [{name(s['fields'].get('status'))}] {s['fields'].get('summary')}"
                                     for s in f["subtasks"]] + [""]
    if f.get("issuelinks"):
        L += ["## Linked issues", ""]
        for l in f["issuelinks"]:
            other = l.get("outwardIssue") or l.get("inwardIssue")
            rel = l["type"]["outward"] if "outwardIssue" in l else l["type"]["inward"]
            L.append(f"- {rel} {other['key']} [{name(other['fields'].get('status'))}] {other['fields'].get('summary')}")
        L.append("")
    if remote:
        L += ["## Remote links (Confluence, Figma, ...)", ""] + \
             [f"- [{r['object'].get('title')}]({r['object'].get('url')})" for r in remote] + [""]
    if f.get("attachment"):
        L += ["## Attachments", ""] + [f"- {a['filename']} ({a.get('mimeType')}, {a.get('size')} B)"
                                       for a in f["attachment"]] + [""]
    comments = (f.get("comment") or {}).get("comments", [])
    if comments:
        L += [f"## Comments ({len(comments)})", ""]
        for cm in comments:
            L += [f"### {name(cm.get('author'))} - {cm.get('created', '')[:16]}", "", adf_to_md(cm.get("body"))]
    return "\n".join(L).rstrip() + "\n"


# ---------------------------------------------------------------- main
def parse_key(s):
    m = re.search(r"[A-Z][A-Z0-9]+-\d+", s)
    return m.group(0) if m else s


def main():
    ap = argparse.ArgumentParser(description="Read Jira tickets")
    ap.add_argument("keys", nargs="*", help="Issue keys or Jira URLs")
    ap.add_argument("--jql", help="JQL search (lists matching issues)")
    ap.add_argument("--max", type=int, default=50)
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("-o", "--out", help="Output directory (writes <KEY>.md / .json)")
    ap.add_argument("--download-attachments", action="store_true")
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true", help="Verify credentials")
    args = ap.parse_args()

    jira = Jira(load_config(args.config))
    if args.check:
        me = jira.myself()
        print(f"OK - logged in as {me.get('displayName')} ({me.get('emailAddress')}) on {jira.base}")
        return
    if args.jql:
        for i in jira.search(args.jql, args.max):
            f = i["fields"]
            print(f"{i['key']}\t[{name(f.get('status'))}]\t{name(f.get('issuetype'))}\t{f.get('summary')}")
        if not args.keys:
            return
    if not args.keys:
        ap.error("give at least one issue key, --jql, or --check")
    if args.out:
        os.makedirs(args.out, exist_ok=True)

    for raw in args.keys:
        key = parse_key(raw)
        iss = jira.issue(key)
        remote = jira.remote_links(key)
        text = json.dumps({"issue": iss, "remote_links": remote}, ensure_ascii=False, indent=2) \
            if args.format == "json" else issue_to_md(iss, remote)
        if args.out:
            p = os.path.join(args.out, f"{key}.{args.format}")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"wrote {p}", file=sys.stderr)
        else:
            print(text)
        if args.download_attachments:
            adir = os.path.join(args.out or ".", f"{key}_attachments")
            os.makedirs(adir, exist_ok=True)
            for a in iss["fields"].get("attachment") or []:
                with open(os.path.join(adir, a["filename"]), "wb") as fh:
                    fh.write(jira.download(a["content"]))
                print(f"downloaded {adir}/{a['filename']}", file=sys.stderr)


if __name__ == "__main__":
    main()
