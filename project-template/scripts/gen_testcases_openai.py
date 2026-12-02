#!/usr/bin/env python3
"""
gen_testcases_openai.py - Generate test cases with the OpenAI API (stdlib only, no pip install).

Same pipeline as skill `generate-testcase`, but the test cases are written by an OpenAI model
instead of Claude:
  Jira ticket (scripts/jira_reader.py) or requirement file
  -> guidelines/testcase-generation-prompt.txt ({requirement} filled in)
  -> OpenAI Responses API
  -> tickets/<KEY>/testcases_<YYYY-MM-DD>[_vN].csv  (QUOTE_ALL, real newlines in Test Steps)
  -> scripts/validate_testcases_csv.py

OpenAI credentials (first match wins):
  1. --openai-config <file.json>
  2. Env vars: OPENAI_API_KEY (+ optional OPENAI_MODEL)
  3. ~/Projects/CLAUDE/openai_config.json   {"api_key": "sk-...", "model": "gpt-5"}
Jira credentials: same as jira_reader.py; --config defaults to ~/Projects/CLAUDE/jira_config.json.

Usage (run from the project folder):
  python3 scripts/gen_testcases_openai.py MART-3129
  python3 scripts/gen_testcases_openai.py MART-3129 MART-3124 --model gpt-5
  python3 scripts/gen_testcases_openai.py https://ossworks.atlassian.net/browse/MART-3129
  python3 scripts/gen_testcases_openai.py --requirement-file req.md --key MART-3129
  python3 scripts/gen_testcases_openai.py MART-3129 --dry-run  # read Jira + build prompt, no OpenAI call, no file written
  python3 scripts/gen_testcases_openai.py --check            # test the OpenAI key

Exit code 0 = all CSVs saved and valid, 1 = any key failed or validation error.
"""
import argparse
import csv
import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import jira_reader  # noqa: E402

PROMPT_FILE = os.path.join(PROJECT, "guidelines", "testcase-generation-prompt.txt")
VALIDATOR = os.path.join(HERE, "validate_testcases_csv.py")
CFG_DIR = os.path.expanduser("~/Projects/CLAUDE")
DEFAULT_MODEL = "gpt-5"
OWNER = "__QC_NAME__"  # filled in by install.sh; validator requires this exact value
API_URL = "https://api.openai.com/v1/responses"

HEADER = ["Test Case ID", "Requirement ID", "Type", "Scenario", "Test Data", "Test Steps",
          "Actual Result", "Expect Result", "Severity", "Tags", "Automation Candidate",
          "Status", "Owner", "Note"]
COL = {"steps": 5, "actual": 6, "status": 11, "owner": 12}


# ---------------------------------------------------------------- OpenAI
def load_openai(path=None):
    cfg = {}
    if path:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    elif os.environ.get("OPENAI_API_KEY"):
        cfg = {"api_key": os.environ["OPENAI_API_KEY"], "model": os.environ.get("OPENAI_MODEL")}
    else:
        p = os.path.join(CFG_DIR, "openai_config.json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                cfg = json.load(f)
    if not cfg.get("api_key"):
        sys.exit("ERROR: missing OpenAI key. Set OPENAI_API_KEY or create "
                 "~/Projects/CLAUDE/openai_config.json (see script header).")
    return cfg


def call_openai(cfg, model, prompt, timeout=600):
    body = json.dumps({"model": model, "input": prompt}).encode()
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {cfg['api_key']}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            res = json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:500]
        hints = {401: "bad OpenAI API key", 403: "blocked (proxy?) or no access to model",
                 404: "unknown model", 429: "rate limit / quota exceeded"}
        raise RuntimeError(f"OpenAI {e.code} ({hints.get(e.code, 'HTTP error')}): {msg}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"cannot reach api.openai.com: {e.reason}")
    text = "".join(c.get("text", "") for item in res.get("output", []) if item.get("type") == "message"
                   for c in item.get("content", []) if c.get("type") == "output_text")
    if not text.strip():
        raise RuntimeError(f"OpenAI returned no text (status={res.get('status')})")
    return text


# ---------------------------------------------------------------- CSV
def strip_fence(text):
    lines = text.strip().splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
    return "\n".join(lines).strip()


def normalize_csv(text):
    rows = [r for r in csv.reader(io.StringIO(strip_fence(text))) if any(c.strip() for c in r)]
    if not rows:
        raise RuntimeError("OpenAI output contains no CSV rows")
    for r in rows[1:]:
        if len(r) != len(HEADER):
            continue  # leave as is; validator reports column-count errors
        r[COL["steps"]] = r[COL["steps"]].replace("\\n", "\n")
        r[COL["actual"]] = r[COL["actual"]].strip() or "N/A"
        r[COL["status"]] = r[COL["status"]].strip() or "In-Test"
        r[COL["owner"]] = OWNER
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def output_path(key, create=True):
    try:
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m-%d")
    except Exception:
        today = datetime.now().strftime("%Y-%m-%d")
    d = os.path.join(PROJECT, "tickets", key)
    if create:
        os.makedirs(d, exist_ok=True)
    base, n = os.path.join(d, f"testcases_{today}"), 1
    path = base + ".csv"
    while os.path.exists(path):  # never overwrite
        n += 1
        path = f"{base}_v{n}.csv"
    return path


# ---------------------------------------------------------------- main
def generate(key, requirement, ocfg, model, dry_run=False):
    with open(PROMPT_FILE, encoding="utf-8") as f:
        prompt = f.read().replace("{requirement}", requirement)  # not str.format: prompt may contain braces
    if dry_run:
        rel = os.path.relpath(output_path(key, create=False), PROJECT)
        head = [l for l in requirement.splitlines() if l.strip()][:12]
        print(f"[{key}] DRY RUN — model {model}, prompt {len(prompt):,} chars (~{len(prompt) // 4:,} tokens)")
        print(f"[{key}] would save {rel}")
        print("\n".join(f"    | {l[:110]}" for l in head))
        return rel, True
    print(f"[{key}] calling OpenAI ({model})...", flush=True)
    csv_text = normalize_csv(call_openai(ocfg, model, prompt))
    path = output_path(key)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(csv_text)
    rel = os.path.relpath(path, PROJECT)
    print(f"[{key}] saved {rel}")
    ok = subprocess.run([sys.executable, VALIDATOR, path]).returncode == 0
    return rel, ok


def main():
    ap = argparse.ArgumentParser(description="Generate test case CSV with OpenAI")
    ap.add_argument("keys", nargs="*", help="Jira keys or links (MART-3129 ...)")
    ap.add_argument("--requirement-file", help="use this requirement text instead of reading Jira")
    ap.add_argument("--key", help="folder name for --requirement-file (default NO-KEY)")
    ap.add_argument("--model", help=f"OpenAI model (default: config/OPENAI_MODEL or {DEFAULT_MODEL})")
    ap.add_argument("--config", help="Jira config json (default ~/Projects/CLAUDE/jira_config.json)")
    ap.add_argument("--openai-config", help="OpenAI config json")
    ap.add_argument("--check", action="store_true", help="test the OpenAI key and exit")
    ap.add_argument("--dry-run", action="store_true",
                    help="read requirement + build prompt only; no OpenAI call, no file written")
    args = ap.parse_args()

    if args.dry_run:  # no key needed
        ocfg = {}
        model = args.model or os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL
    else:
        ocfg = load_openai(args.openai_config)
        model = args.model or ocfg.get("model") or DEFAULT_MODEL

    if args.check:
        try:
            call_openai(ocfg, model, "Reply with OK.", timeout=120)
        except RuntimeError as e:
            sys.exit(f"ERROR: {e}")
        print(f"OK — OpenAI key works, model {model}")
        return

    jobs = []  # (key, requirement-or-None)
    if args.requirement_file:
        with open(args.requirement_file, encoding="utf-8") as f:
            jobs.append(((args.key or "NO-KEY").upper(), f.read()))
    jobs += [(jira_reader.parse_key(k).upper(), None) for k in args.keys]
    if not jobs:
        ap.error("give Jira keys or --requirement-file")

    jira = None
    results, failed = [], []
    for key, req in jobs:
        try:
            if req is None:
                if jira is None:
                    jcfg = args.config or os.path.join(CFG_DIR, "jira_config.json")
                    jira = jira_reader.Jira(jira_reader.load_config(jcfg if os.path.isfile(jcfg) else None))
                req = jira_reader.issue_to_md(jira.issue(key), jira.remote_links(key))
            rel, ok = generate(key, req, ocfg, model, args.dry_run)
            results.append((key, rel, ok))
            if not ok:
                failed.append(key)
        except SystemExit as e:  # jira_reader exits with its own "ERROR ..." message
            print(f"[{key}] {e}")
            failed.append(key)
        except (RuntimeError, OSError) as e:
            print(f"[{key}] ERROR: {e}")
            failed.append(key)

    print("\nSUMMARY")
    for key, rel, ok in results:
        status = "dry run, nothing written" if args.dry_run else ("valid" if ok else "VALIDATION ERRORS (see above)")
        print(f"  {key}: {rel} — {status}")
    if failed:
        print(f"  failed: {', '.join(failed)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
