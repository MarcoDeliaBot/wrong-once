import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPTS = ROOT / "skills/wrong-once/scripts"
TODAY = dt.date.today()


def ago(n):
    return (TODAY - dt.timedelta(days=n)).isoformat()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if k != "WRONG_ONCE_HOME"}
        self.led("init")
        self.file = self.dir / ".wrong-once/ledger.jsonl"

    def led(self, *args, code=0, cwd=None, stdin=None):
        r = subprocess.run([sys.executable, str(SCRIPTS / "ledger.py"), *args], cwd=cwd or self.dir, input=stdin,
                           capture_output=True, text=True, encoding="utf-8", env=self.env)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def hook(self, event, cwd=None, raw=None, **data):
        data = {"session_id": "s1", "cwd": str(cwd or self.dir), **data}
        r = subprocess.run([sys.executable, str(SCRIPTS / "hook.py"), event], input=raw or json.dumps(data),
                           capture_output=True, text=True, encoding="utf-8", env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def mistake(self, day=0, kind="wrong-time", rule="be careful"):
        return self.led("mistake", "--kind", kind, "--what", "x", "--rule", rule, "--day", ago(day))

    def method(self, change, *extra, code=0):
        return self.led("method", "--kind", "wrong-time", "--by", "source", "--change", change, *extra, code=code)

    def guard(self, pattern=r"\w''\w", bad="O''Brien", good="O'Brien", action="warn", code=0):
        return self.led("guard", "--kind", "wrong-time", "--pattern", pattern, "--say", "one apostrophe",
                        "--bad", bad, "--good", good, "--action", action, code=code)


class Ledger(Base):
    def tried(self, *extra, code=0, result="failed", where="copy"):
        return self.led("tried", "--problem", "Page is blank", "--way", "Clear the cache", "--result", result,
                        "--why", "still blank", "--where", where, *extra, code=code)

    def test_same_day_counts_once(self):
        self.mistake()
        self.assertIn("1 different day(s)", self.mistake())
        self.led("check")

    def test_second_day_opens_and_method_closes(self):
        self.mistake(1)
        self.assertIn("Change the method", self.mistake(0, kind="Wrong time"))
        self.led("check", code=1)
        self.method("read the clock")
        self.led("check")

    def test_third_day_reopens_and_asks_why_the_method_was_silent(self):
        self.mistake(2)
        self.mistake(1)
        self.method("read the clock")
        self.assertIn("higher up", self.mistake(0))
        self.led("check", code=1)
        self.assertIn("already failed", self.method("Read the clock.", code=2))
        self.assertIn("--old-method", self.method("stamp it by script", code=2))
        self.method("stamp it by script", "--old-method", "not-run")
        self.led("check")

    def test_old_rule_is_not_a_new_method(self):
        self.mistake()
        self.method("Be careful!", code=2)

    def test_failed_way_is_refused_unless_something_changed(self):
        self.tried()
        self.assertIn("already failed", self.tried(code=2, result="unclear"))
        self.tried("--changed", "new server", result="worked")

    def test_live_needs_reason_and_undo(self):
        self.tried(where="live", code=2)
        self.tried("--reason", "no staging", "--undo", "backup", where="live")

    def test_secret_is_not_written(self):
        self.led("mistake", "--kind", "k", "--what", "password: hunter2222", "--rule", "r", code=2)
        self.led("mistake", "--kind", "k", "--what", "ghp_" + "a" * 30, "--rule", "r", code=2)
        self.assertEqual(self.file.read_text(), "")

    def test_future_day_refused(self):
        self.led("mistake", "--kind", "k", "--what", "x", "--rule", "r", "--day", ago(-1), code=2)

    def test_look_and_unicode(self):
        self.mistake(rule="perché è così")
        self.guard()
        self.assertIn("perché", self.led("look", "perché"))
        self.assertIn("GUARD G1", self.led("look", "apostrophe"))
        self.assertIn("Nothing recorded", self.led("look", "zebra"))

    def test_broken_file_is_not_overwritten(self):
        self.file.write_text("broken\n")
        self.led("mistake", "--kind", "k", "--what", "x", "--rule", "r", code=2)
        self.assertEqual(self.file.read_text(), "broken\n")

    def test_init_keeps_profile_and_subfolder_finds_ledger(self):
        profile = self.dir / ".wrong-once/profile.md"
        profile.write_text("mine")
        self.led("init")
        self.assertEqual(profile.read_text(), "mine")
        sub = self.dir / "a/b"
        sub.mkdir(parents=True)
        self.led("mistake", "--kind", "k", "--what", "x", "--rule", "r", cwd=sub)
        self.assertIn('"k"', self.file.read_text())

    def test_shared_home(self):
        self.env["WRONG_ONCE_HOME"] = str(self.dir / "shared")
        self.led("init")
        self.mistake()
        self.assertTrue((self.dir / "shared/ledger.jsonl").read_text())
        self.assertEqual(self.file.read_text(), "")

    def test_guard_must_be_proven(self):
        self.assertIn("Record it first", self.guard(code=2))
        self.mistake()
        self.assertIn("does not catch", self.guard(bad="O'Brien", code=2))
        self.assertIn("also catches", self.guard(pattern="Brien", code=2))
        self.guard(pattern="(", code=2)
        self.guard()

    def test_scan_and_retire(self):
        self.mistake()
        (self.dir / "bad.txt").write_text("one\ntwo O''Neil\n", encoding="utf-8")
        self.led("guard", "--kind", "wrong-time", "--pattern", r"\w''\w", "--say", "s", "--bad", "@bad.txt",
                 "--good", "O'Neil")
        self.assertIn("bad.txt:2: G1", self.led("scan", "bad.txt", code=1))
        self.led("scan", "-", stdin="fine", code=0)
        self.led("retire", "G1", "--why", "noisy")
        self.led("scan", "bad.txt")
        self.led("retire", "G1", "--why", "again", code=2)

    def shift_methods(self, days):
        events = [json.loads(line) for line in self.file.read_text(encoding="utf-8").splitlines()]
        for e in events:
            if e["type"] == "method":
                e["at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
        self.file.write_text("\n".join(map(json.dumps, events)) + "\n", encoding="utf-8")

    def test_report_does_not_claim_too_early(self):
        self.mistake(30)
        self.method("read the clock")
        self.assertIn("too early (0 of 14 days)", self.led("report"))
        self.shift_methods(20)
        self.assertIn("held for 20 days", self.led("report"))
        self.mistake(3)
        self.assertIn("Came back anyway: 1", self.led("report"))


class Hooks(Base):
    def test_silent_without_ledger_and_on_bad_input(self):
        with tempfile.TemporaryDirectory() as other:
            for event in ("session", "prompt", "tool", "stop"):
                self.assertIsNone(self.hook(event, cwd=other, prompt="No, that's wrong", tool_input={"command": "x"}))
        self.assertIsNone(self.hook("prompt", raw="not json"))

    def test_damaged_ledger_is_reported_not_hidden(self):
        self.file.write_text("broken\n")
        self.assertIn("damaged", self.hook("session")["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("tool", tool_input={"command": "x"}))

    def test_session_shows_open_items(self):
        self.mistake(1)
        self.mistake()
        text = self.hook("session")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("OPEN: 'wrong-time' came back on 2", text)
        self.assertIn("be careful", text)

    def test_corrections_in_several_languages(self):
        for text in ("No, that's wrong", "are you sure?", "please check again", "It is still broken", "verifica meglio",
                     "forse ti sbagli", "Sei sicuro?", "¿Estás seguro?", "te equivocas", "Bist du sicher?",
                     "c'est faux", "tem certeza?"):
            self.assertIsNotNone(self.hook("prompt", prompt=text), text)

    def test_ordinary_messages_stay_quiet(self):
        for text in ("Write a page about plumbing", "No problem, go ahead", "add a login form", "sì, procedi",
                     "There are no errors now, thanks", "Nota: usa il blu", "Nonna's recipe page", "non ho capito il prezzo"):
            self.assertIsNone(self.hook("prompt", prompt=text), text)

    def test_stop_asks_once_then_lets_go(self):
        self.hook("prompt", prompt="No, that's wrong")
        self.assertEqual(self.hook("stop")["decision"], "block")
        self.assertIsNone(self.hook("stop"))

    def test_stop_is_satisfied_by_entry_or_dismiss(self):
        self.hook("prompt", prompt="No, that's wrong")
        self.mistake()
        self.assertIsNone(self.hook("stop"))
        self.hook("prompt", prompt="are you sure?")
        self.led("dismiss", "--why", "it was right")
        self.assertIsNone(self.hook("stop"))

    def test_user_text_is_not_stored(self):
        self.hook("prompt", prompt="No, that's wrong, Mrs Secretname")
        for path in (self.dir / ".wrong-once").iterdir():
            self.assertNotIn("Secretname", path.read_text(encoding="utf-8"))

    def test_tool_guard_warns_blocks_and_ignores_the_ledger(self):
        self.mistake()
        self.guard()
        warn = self.hook("tool", tool_input={"content": "Mr O''Brien"})["hookSpecificOutput"]
        self.assertIn("G1", warn["additionalContext"])
        self.assertNotIn("permissionDecision", warn)
        self.assertIsNone(self.hook("tool", tool_input={"old_string": "O''Brien", "new_string": "O'Brien"}))
        self.guard(action="block")
        self.assertEqual(self.hook("tool", tool_input={"command": "echo O''Brien"})
                         ["hookSpecificOutput"]["permissionDecision"], "deny")
        for own in ("python x/ledger.py mistake", 'cd "C:/my work" && python "C:/a b/ledger.py" mistake',
                    "/usr/bin/python3 ledger.py mistake"):
            self.assertIsNone(self.hook("tool", tool_input={"command": own + " --what \"O''Brien\""}), own)
        for other in ("python ledger.py check; echo O''Brien", "python ledger.py check && echo O''Brien",
                      "cd x && echo O''Brien # python ledger.py x", "python evil.py ledger.py O''Brien",
                      "cd $(echo O''Brien) && python ledger.py check"):
            self.assertIsNotNone(self.hook("tool", tool_input={"command": other}), other)


class Package(unittest.TestCase):
    def test_json_files_and_hook_paths(self):
        for name in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "hooks/hooks.json"):
            json.loads((ROOT / name).read_text(encoding="utf-8"))
        self.assertIn("skills/wrong-once/scripts/hook.py", (ROOT / "hooks/hooks.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "skills/wrong-once/SKILL.md").read_text(encoding="utf-8").startswith("---\nname: wrong-once\n"))


if __name__ == "__main__":
    unittest.main()
