#!/usr/bin/env python3
"""Wrong Once ledger: counts repeated mistakes, proves guards, remembers failed ways.

Standard library only, no network. Data: .wrong-once/ledger.jsonl in the project,
or the folder named by WRONG_ONCE_HOME. One event per line, append only.
Exit codes: 0 fine, 1 open items or guard matches, 2 refused or wrong use.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

FOLDER = ".wrong-once"
PROFILE = """# Profile

Fill this in once. The agent reads it at the start of every session.

## What the user looks at
(pages, inbox, dashboards: the places that decide whether something really worked)

## Always ask before
(for example: prices, payments, messages to customers, deleting data)

## How to answer
(language, length, format)
"""
SECRETS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{16,}",
    r"\bgh[pousr]_[A-Za-z0-9]{20,}",
    r"\bgithub_pat_[A-Za-z0-9_]{20,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bAIza[0-9A-Za-z_-]{30,}",
    r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.",
    r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*\S{6,}",
]
ENOUGH_DAYS = 14


def stop(message):
    print("REFUSED: " + message, file=sys.stderr)
    raise SystemExit(2)


def home(start=None):
    """The ledger folder: WRONG_ONCE_HOME, else the nearest .wrong-once upwards, else here."""
    if os.environ.get("WRONG_ONCE_HOME"):
        return Path(os.environ["WRONG_ONCE_HOME"]).expanduser()
    here = Path(start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / FOLDER).is_dir():
            return folder / FOLDER
    return here / FOLDER


def norm(text):
    return " ".join(re.findall(r"\w+", text.lower()))


def slug(text):
    return "-".join(re.findall(r"\w+", text.lower().replace("_", " ")))


def load(folder=None):
    path, events = (folder or home()) / "ledger.jsonl", []
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    stop(f"{path} line {number} is not valid JSON. Repair it; nothing was written.")
    return sorted(events, key=lambda e: e["at"])


def save(event):
    for value in event.values():
        if isinstance(value, str) and any(re.search(p, value) for p in SECRETS):
            stop("this text looks like it contains a secret. Nothing was written.")
    folder = home()
    folder.mkdir(parents=True, exist_ok=True)
    event = {"at": dt.datetime.now(dt.timezone.utc).isoformat(), **event}
    with (folder / "ledger.jsonl").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def of(events, type_, kind=None):
    return [e for e in events if e["type"] == type_ and (kind is None or e.get("kind") == kind)]


def days_of(events, kind):
    return sorted({e["day"] for e in of(events, "mistake", kind)})


def kinds_of(events):
    return sorted({e["kind"] for e in of(events, "mistake")})


def is_open(events, kind):
    """Open: seen on two or more days, and no new method since the latest day began."""
    days = days_of(events, kind)
    if len(days) < 2:
        return False
    since = min(e["at"] for e in of(events, "mistake", kind) if e["day"] == days[-1])
    return not any(e["at"] > since for e in of(events, "method", kind))


def current(events, kind):
    methods = of(events, "method", kind)
    return methods[-1]["change"] if methods else of(events, "mistake", kind)[-1]["rule"]


def guards_of(events):
    retired = {e["id"] for e in of(events, "retire")}
    return [g for g in of(events, "guard") if g["id"] not in retired]


def matches(guard, text):
    return re.search(guard["pattern"], text, re.MULTILINE)


def known_kind(events, text):
    kind = slug(text)
    if kind not in kinds_of(events):
        stop(f"no mistake of kind '{kind}' is recorded yet. Record it first with 'mistake', then repeat this "
             f"command. Known kinds: {', '.join(kinds_of(events)) or 'none'}")
    return kind


def text_of(value):
    """A literal text, or the content of a file when written as @path."""
    if not value.startswith("@"):
        return value
    try:
        return Path(value[1:]).read_text(encoding="utf-8")
    except OSError as error:
        stop(f"cannot read {value[1:]}: {error.strerror}")


def cmd_init(_):
    folder = home() if os.environ.get("WRONG_ONCE_HOME") else Path.cwd() / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "profile.md").exists():
        (folder / "profile.md").write_text(PROFILE, encoding="utf-8")
    (folder / "ledger.jsonl").touch()
    print(f"Ready: {folder}")


def cmd_mistake(a):
    events, today = load(), dt.date.today()
    try:
        day = dt.date.fromisoformat(a.day) if a.day else today
    except ValueError:
        stop("--day must be YYYY-MM-DD.")
    if day > today:
        stop("--day is in the future.")
    kind, known = slug(a.kind), kinds_of(events)
    if not kind:
        stop("--kind is empty.")
    save({"type": "mistake", "kind": kind, "day": day.isoformat(), "what": a.what, "rule": a.rule})
    if kind not in known and known:
        print("New kind. Existing kinds, in case the cause is the same: " + ", ".join(known))
    events = load()
    days = days_of(events, kind)
    print(f"{kind}: {len(days)} different day(s): {', '.join(days)}")
    if not is_open(events, kind):
        print("DO: repair it and keep to the rule. If a text pattern can catch it, add a guard."
              if len(days) == 1 else "Already handled for the latest day: the new method is recorded.")
    elif len(days) == 2:
        print("DO: the rule did not hold. Change the method, then record it with 'method'.")
    else:
        print("DO: the new method failed too. Look for the cause higher up, take it to the user "
              "with your advice, then record the decision with 'method'.")


def cmd_method(a):
    events = load()
    kind = known_kind(events, a.kind)
    methods = of(events, "method", kind)
    old = {norm(e["rule"]) for e in of(events, "mistake", kind)} | {norm(e["change"]) for e in methods}
    if norm(a.change) in old:
        stop("this is the rule or method that already failed. Change it.")
    if methods and not a.old_method:
        stop("a method already existed. Find out why it did not stop the mistake: "
             "--old-method too-narrow | not-run | wrong-cause")
    event = {"type": "method", "kind": kind, "by": a.by, "change": a.change}
    if a.old_method:
        event["old_method"] = a.old_method
    save(event)
    print(f"{kind}: new method recorded ({a.by}). Test it on the case that failed.")


def cmd_guard(a):
    events = load()
    kind = known_kind(events, a.kind)
    bad, good = text_of(a.bad), text_of(a.good)
    if len(a.pattern) > 300:
        stop("the pattern is longer than 300 characters.")
    try:
        found = re.compile(a.pattern, re.MULTILINE)
    except re.error as error:
        stop(f"the pattern is not valid: {error}")
    if not bad.strip() or not good.strip():
        stop("--bad and --good must not be empty.")
    if not found.search(bad):
        stop("the guard does not catch the text that caused the mistake.")
    if found.search(good):
        stop("the guard also catches the correct text.")
    number = f"G{len(of(events, 'guard')) + 1}"
    save({"type": "guard", "id": number, "kind": kind, "pattern": a.pattern, "say": a.say,
          "action": a.action, "bad": bad[:500], "good": good[:500]})
    print(f"{number} added: catches the original mistake, leaves the correct text alone ({a.action}).")


def cmd_retire(a):
    if a.id not in {g["id"] for g in guards_of(load())}:
        stop(f"no active guard {a.id}.")
    save({"type": "retire", "id": a.id, "why": a.why})
    print(f"{a.id} retired.")


def cmd_scan(a):
    guards, hits = guards_of(load()), 0
    for name in a.files:
        text = sys.stdin.read() if name == "-" else text_of("@" + name)
        for guard in guards:
            found = matches(guard, text)
            if found:
                hits += 1
                line = text.count("\n", 0, found.start()) + 1
                piece = " ".join(text[max(0, found.start() - 30):found.end() + 30].split())
                print(f"{name}:{line}: {guard['id']} {guard['kind']}: {guard['say']}\n    {piece[:160]}")
    if hits:
        raise SystemExit(1)
    print(f"Clean: {len(a.files)} input(s), {len(guards)} guard(s).")


def cmd_tried(a):
    if a.where == "live" and not (a.reason and a.undo):
        stop("a live test is a choice: give --reason (why a copy is not enough) and --undo (how to go back).")
    if not a.changed:
        for e in of(load(), "tried"):
            if (e["result"] == "failed" and norm(e["problem"]) == norm(a.problem)
                    and norm(e["way"]) == norm(a.way)):
                stop(f"this way already failed ({e['at'][:10]}): {e['why']}. "
                     "Try another way, or say what is different with --changed.")
    event = {"type": "tried", "problem": a.problem, "way": a.way, "result": a.result,
             "why": a.why, "where": a.where}
    event.update({k: getattr(a, k) for k in ("reason", "undo", "changed") if getattr(a, k)})
    save(event)
    print("Recorded.")


def cmd_dismiss(a):
    save({"type": "dismiss", "why": a.why})
    print("Noted: not a correction.")


def cmd_look(a):
    words, hits = norm(" ".join(a.words)).split(), []
    for e in load():
        if e["type"] in ("mistake", "method", "tried", "guard"):
            text = norm(" ".join(str(v) for k, v in e.items() if k not in ("at", "type")))
            score = sum(w in text for w in words)
            if score:
                hits.append((score, e))
    hits.sort(key=lambda h: (-h[0], h[1]["at"]))
    for _, e in hits[:a.limit]:
        when = e.get("day", e["at"][:10])
        print(when, {
            "tried": lambda: f"TRIED [{e['result']}] {e['problem']}: {e['way']} -> {e['why']}",
            "mistake": lambda: f"MISTAKE {e['kind']}: {e['what']} -> rule: {e['rule']}",
            "method": lambda: f"METHOD {e['kind']} ({e['by']}): {e['change']}",
            "guard": lambda: f"GUARD {e['id']} {e['kind']}: {e['say']}",
        }[e["type"]]())
    if not hits:
        print("Nothing recorded about this yet.")


def cmd_check(_):
    events = load()
    pending = [k for k in kinds_of(events) if is_open(events, k)]
    for kind in pending:
        print(f"OPEN {kind}: came back on {len(days_of(events, kind))} different days, method not changed.")
    if pending:
        raise SystemExit(1)
    print("No open items.")


def verdict(events, kind, today):
    """Did the latest method hold? Only later days count, and only after enough time."""
    methods = of(events, "method", kind)
    if not methods:
        return "no method yet"
    since = dt.datetime.fromisoformat(methods[-1]["at"]).astimezone().date()
    if any(day > since.isoformat() for day in days_of(events, kind)):
        return "came back"
    waited = (today - since).days
    return f"held for {waited} days" if waited >= ENOUGH_DAYS else f"too early ({waited} of {ENOUGH_DAYS} days)"


def cmd_report(_):
    events, today = load(), dt.date.today()
    kinds, tried = kinds_of(events), of(events, "tried")
    print("| Kind | Different days | Last seen | Current rule or method | Result |\n|---|---|---|---|---|")
    results = []
    for kind in sorted(kinds, key=lambda k: (-len(days_of(events, k)), k)):
        days, result = days_of(events, kind), verdict(events, kind, today)
        results.append(result)
        text = current(events, kind).replace("|", "/").replace("\n", " ")
        print(f"| {kind} | {len(days)} | {days[-1]} | {text} | {'OPEN' if is_open(events, kind) else result} |")
    print(f"\nKinds of mistake: {len(kinds)}. Came back on another day: "
          f"{sum(len(days_of(events, k)) > 1 for k in kinds)}.\n"
          f"Methods that held {ENOUGH_DAYS}+ days: {sum(r.startswith('held') for r in results)}. "
          f"Came back anyway: {results.count('came back')}. "
          f"Too early to say: {sum(r.startswith('too early') for r in results)}.\n"
          f"Active guards: {len(guards_of(events))}. Ways tried: {len(tried)}, "
          f"failed: {sum(e['result'] == 'failed' for e in tried)}.")


def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, run, help_, required=(), optional=()):
        c = sub.add_parser(name, help=help_)
        for option in required:
            c.add_argument("--" + option, required=True)
        for option in optional:
            c.add_argument("--" + option)
        c.set_defaults(run=run)
        return c

    add("init", cmd_init, "create the ledger folder")
    add("mistake", cmd_mistake, "record a mistake and count its days (--day only for a past day you can prove)",
        ("kind", "what", "rule"), ("day",))
    c = add("method", cmd_method, "record the new method for a mistake", ("kind", "change"))
    c.add_argument("--by", required=True, choices=["design", "check", "script", "template", "source", "process"])
    c.add_argument("--old-method", choices=["too-narrow", "not-run", "wrong-cause"])
    c = add("guard", cmd_guard, "add a text guard, proven on the original mistake (@file reads a file)",
            ("kind", "pattern", "say", "bad", "good"))
    c.add_argument("--action", choices=["warn", "block"], default="warn")
    c = add("retire", cmd_retire, "switch a guard off", ("why",))
    c.add_argument("id")
    c = add("scan", cmd_scan, "check files, or - for stdin, against the guards")
    c.add_argument("files", nargs="+")
    c = add("tried", cmd_tried, "record a way you tried", ("problem", "way", "why"), ("reason", "undo", "changed"))
    c.add_argument("--result", required=True, choices=["worked", "failed", "unclear"])
    c.add_argument("--where", required=True, choices=["copy", "live", "read-only"])
    add("dismiss", cmd_dismiss, "the last message was not a correction", ("why",))
    c = add("look", cmd_look, "search mistakes, methods, guards and ways tried")
    c.add_argument("words", nargs="+")
    c.add_argument("--limit", type=int, default=15)
    add("check", cmd_check, "exit 1 if a returned mistake has no new method")
    add("report", cmd_report, "table, and whether the methods held")
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
