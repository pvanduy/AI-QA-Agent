"""Tests for the QA framework scripts and installer. Stdlib only:

    python3 -m unittest discover -s tests -v
"""
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "project-template"
SCRIPTS = TPL / "scripts"
sys.path.insert(0, str(SCRIPTS))

import gen_testcases_openai as gen  # noqa: E402
import jira_reader  # noqa: E402
import validate_testcases_csv as validator  # noqa: E402

HEADER = validator.HEADER


def tc_row(n=1, **over):
    row = {
        "Test Case ID": f"TC_{n:03d}", "Requirement ID": "AC.01", "Type": "Functional",
        "Scenario": "Open overview", "Test Data": "N/A",
        "Test Steps": "Step1. Open the app\nStep2. Click Overview",
        "Actual Result": "N/A", "Expect Result": "Overview page is displayed",
        "Severity": "High", "Tags": "Smoke", "Automation Candidate": "Manual",
        "Status": "In-Test", "Owner": "__QC_NAME__", "Note": "",
    }
    row.update(over)
    return [row[h] for h in HEADER]


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows([HEADER] + rows)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


class ValidatorTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "tc.csv")

    def validate(self, *args):
        return run([sys.executable, str(SCRIPTS / "validate_testcases_csv.py"), self.path, *args])

    def test_valid_file_passes(self):
        write_csv(self.path, [tc_row(1), tc_row(2, Type="Negative")])
        r = self.validate()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("KẾT QUẢ: OK", r.stdout)

    def test_bad_values_fail(self):
        write_csv(self.path, [tc_row(1, Type="Smoke", Severity="Urgent",
                                     **{"Test Steps": "Open the app"})])
        r = self.validate()
        self.assertEqual(r.returncode, 1)
        for msg in ("Type 'Smoke'", "Severity 'Urgent'", "Step1."):
            self.assertIn(msg, r.stdout)

    def test_fix_converts_literal_newlines_and_quotes(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(",".join(HEADER) + "\n")
            row = tc_row(1, **{"Test Steps": "Step1. Open the app\\nStep2. Click Overview"})
            csv.writer(f, lineterminator="\n").writerow(row)
        self.assertEqual(self.validate().returncode, 1)
        r = self.validate("--fix")
        self.assertEqual(r.returncode, 0, r.stdout)


class OpenAIScriptTest(unittest.TestCase):
    def test_normalize_strips_fence_and_sets_defaults(self):
        buf = io.StringIO()
        csv.writer(buf).writerows([HEADER, tc_row(1, **{"Actual Result": "", "Status": "",
                                                       "Owner": "someone",
                                                       "Test Steps": "Step1. A\\nStep2. B"})])
        out = gen.normalize_csv("```csv\n" + buf.getvalue() + "```")
        rows = list(csv.reader(io.StringIO(out)))
        self.assertEqual(rows[0], HEADER)
        r = dict(zip(HEADER, rows[1]))
        self.assertEqual(r["Test Steps"], "Step1. A\nStep2. B")
        self.assertEqual((r["Actual Result"], r["Status"]), ("N/A", "In-Test"))
        self.assertEqual(r["Owner"], gen.OWNER)

    def test_normalize_rejects_empty(self):
        with self.assertRaises(RuntimeError):
            gen.normalize_csv("```\n```")


class JiraConfigTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        self.env = {k: os.environ.get(k) for k in ("HOME", "JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN")}
        self.addCleanup(self._restore)
        self.cwd = os.getcwd()
        os.chdir(self.home)
        self.addCleanup(os.chdir, self.cwd)
        os.environ.update(HOME=self.home, JIRA_BASE_URL="https://env.example",
                          JIRA_EMAIL="env@x", JIRA_API_TOKEN="env-token")

    def _restore(self):
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _load(self):
        # TEAM_CONFIG is computed at import time; recompute for the temp HOME
        jira_reader.TEAM_CONFIG = os.path.expanduser("~/Projects/CLAUDE/jira_config.json")
        return jira_reader.load_config()

    def test_env_used_when_no_config_file(self):
        self.assertEqual(self._load()["base_url"], "https://env.example")

    def test_team_config_file_beats_leftover_env_vars(self):
        d = Path(self.home, "Projects/CLAUDE"); d.mkdir(parents=True)
        (d / "jira_config.json").write_text(json.dumps(
            {"base_url": "https://team.atlassian.net/", "email": "me@x", "api_token": "t"}))
        cfg = self._load()
        self.assertEqual((cfg["base_url"], cfg["email"]), ("https://team.atlassian.net", "me@x"))

    def test_empty_config_template_falls_back_to_env(self):
        d = Path(self.home, "Projects/CLAUDE"); d.mkdir(parents=True)
        (d / "jira_config.json").write_text(json.dumps(
            {"base_url": "https://team.atlassian.net", "email": "", "api_token": ""}))
        self.assertEqual(self._load()["email"], "env@x")


class SprintCleanupTest(unittest.TestCase):
    def test_plan_then_apply_keeps_sprint_tickets(self):
        proj = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, proj)
        shutil.copytree(SCRIPTS, proj / "scripts")
        for key in ("MART-1", "MART-2"):
            (proj / "tickets" / key).mkdir(parents=True)
            (proj / "tickets" / key / "testcases.csv").write_text("x")
        (proj / "jira-out").mkdir()
        (proj / "jira-out" / "latest.md").write_text("keep")
        (proj / "jira-out" / "plan_old.json").write_text("{}")
        (proj / ".agents" / "skills").mkdir(parents=True)
        (proj / ".agents" / "skills" / ".DS_Store").write_text("")
        script = [sys.executable, str(proj / "scripts" / "sprint_cleanup.py")]

        r = run(script + ["plan", "--keep", "MART-2", "--sprint", "20"], cwd=proj)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((proj / "tickets" / "MART-1").exists(), "plan must not delete")

        r = run(script + ["apply", "--confirm"], cwd=proj)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((proj / "tickets" / "MART-1").exists())
        self.assertTrue((proj / "tickets" / "MART-2" / "testcases.csv").exists())
        self.assertTrue((proj / "jira-out" / "latest.md").exists())
        self.assertFalse((proj / "jira-out" / "plan_old.json").exists())


@unittest.skipUnless(shutil.which("zip") and shutil.which("bash"), "needs bash + zip")
class InstallerTest(unittest.TestCase):
    def test_fresh_install_and_migration(self):
        home = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, home)
        proj = home / "Projects" / "qa-proj"
        # simulate an old v1 project
        (proj / ".agents/skills/execute-tcs-agent").mkdir(parents=True)
        (proj / ".agents/skills/execute-tcs-agent/SKILL.md").write_text("old")
        (proj / "tickets/MART-9").mkdir(parents=True)
        (proj / "tickets/MART-9/keep.csv").write_text("mine")
        (home / ".claude/skills/validate-bug").mkdir(parents=True)

        env = dict(os.environ, HOME=str(home))
        r = run(["bash", str(ROOT / "install.sh"), "-y", "--no-open", "--claude-code",
                 "--name", "Test QC", "--project-dir", str(proj)], env=env, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("placeholder chưa điền", r.stdout)

        skills = sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir())
        self.assertEqual(sorted(p.name for p in (proj / ".agents/skills").iterdir()), skills)
        self.assertEqual(sorted(p.name for p in (home / ".claude/skills").iterdir()), skills)
        self.assertEqual(sorted(p.stem for p in (ROOT / "dist").glob("*.zip")), skills)
        self.assertTrue((proj / "tickets/MART-9/keep.csv").exists(), "user data must survive")
        self.assertEqual(list(proj.glob(".obsolete/*/.agents/skills/execute-tcs-agent/SKILL.md")).__len__(), 1)

        for p in list(proj.rglob("*.md")) + list(proj.rglob("*.py")) + list((home / ".claude").rglob("*.md")):
            for ph in ("__PROJECT_DIR__", "__PROJECT_NAME__", "__HOME__", "__QC_NAME__"):
                self.assertNotIn(ph, p.read_text(encoding="utf-8"), f"{ph} left in {p}")
        self.assertIn("Test QC", (proj / "scripts/validate_testcases_csv.py").read_text())

        # second run changes nothing
        r2 = run(["bash", str(ROOT / "install.sh"), "-y", "--no-open"], env=env, cwd=ROOT)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertNotIn("Cập nhật:", r2.stdout)


class RepoCheckTest(unittest.TestCase):
    def test_repo_is_consistent(self):
        r = run([sys.executable, str(ROOT / "tools/check.py")])
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
