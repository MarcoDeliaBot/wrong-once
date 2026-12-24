import datetime as dt
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/twice-shy/scripts/ledger.py"
TODAY = dt.date.today()


def ago(n):
    return (TODAY - dt.timedelta(days=n)).isoformat()


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run_("init")

    def run_(self, *args, code=0):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.tmp.name,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def mistake(self, day=0, kind="wrong-time", rule="be careful"):
        return self.run_("mistake", "--kind", kind, "--what", "x", "--rule", rule, "--day", ago(day))

    def tried(self, *extra, code=0, result="failed", where="copy"):
        return self.run_("tried", "--problem", "Page is blank", "--way", "Clear the cache", "--result", result,
                         "--why", "still blank", "--where", where, *extra, code=code)

    def test_same_day_counts_once(self):
        self.mistake(); out = self.mistake()
        self.assertIn("1 different day(s)", out)
        self.run_("check")

    def test_second_day_opens_and_method_closes(self):
        self.mistake(1); out = self.mistake(0, kind="Wrong time")
        self.assertIn("Change the method", out)
        self.run_("check", code=1)
        self.run_("method", "--kind", "wrong-time", "--guard", "source", "--change", "read the clock")
        self.run_("check")

    def test_third_day_reopens(self):
        self.mistake(2); self.mistake(1)
        self.run_("method", "--kind", "wrong-time", "--guard", "source", "--change", "read the clock")
        self.assertIn("higher up", self.mistake(0))
        self.run_("check", code=1)
        self.run_("method", "--kind", "wrong-time", "--guard", "source", "--change", "Read the clock.", code=2)

    def test_old_rule_is_not_a_new_method(self):
        self.mistake(1); self.mistake()
        self.run_("method", "--kind", "wrong-time", "--guard", "check", "--change", "Be careful!", code=2)

    def test_failed_way_is_refused_unless_something_changed(self):
        self.tried()
        self.assertIn("already failed", self.tried(code=2, result="unclear"))
        self.tried("--changed", "new server", result="worked")

    def test_live_needs_reason_and_undo(self):
        self.tried(where="live", code=2)
        self.tried("--reason", "no staging", "--undo", "backup", where="live")

    def test_secret_is_not_written(self):
        self.run_("mistake", "--kind", "k", "--what", "password: hunter2222", "--rule", "r", code=2)
        self.run_("mistake", "--kind", "k", "--what", "ghp_" + "a" * 30, "--rule", "r", code=2)
        self.assertEqual((Path(self.tmp.name) / ".twice-shy/ledger.jsonl").read_text(), "")

    def test_future_day_refused(self):
        self.run_("mistake", "--kind", "k", "--what", "x", "--rule", "r", "--day", ago(-1), code=2)

    def test_look_report_and_unicode(self):
        self.mistake(1, rule="perché è così"); self.mistake()
        self.assertIn("perché", self.run_("look", "perché"))
        self.assertIn("Came back on another day: 1", self.run_("report"))
        self.assertIn("Nothing recorded", self.run_("look", "zebra"))

    def test_broken_file_is_not_overwritten(self):
        f = Path(self.tmp.name) / ".twice-shy/ledger.jsonl"
        f.write_text("broken\n")
        self.run_("mistake", "--kind", "k", "--what", "x", "--rule", "r", code=2)
        self.assertEqual(f.read_text(), "broken\n")

    def test_init_keeps_profile(self):
        f = Path(self.tmp.name) / ".twice-shy/profile.md"
        f.write_text("mine"); self.run_("init")
        self.assertEqual(f.read_text(), "mine")


if __name__ == "__main__":
    unittest.main()
