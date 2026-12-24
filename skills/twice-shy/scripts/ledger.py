#!/usr/bin/env python3
"""Twice Shy ledger: counts repeated mistakes and remembers the ways already tried.

Standard library only. Data: .twice-shy/ledger.jsonl in the current folder, one event per line.
Exit codes: 0 fine, 1 open items (check), 2 refused or wrong use.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(".twice-shy")
FILE = HERE / "ledger.jsonl"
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


def stop(message):
    print("REFUSED: " + message, file=sys.stderr)
    raise SystemExit(2)


def norm(text):
    return " ".join(re.findall(r"\w+", text.lower()))


def slug(text):
    return "-".join(re.findall(r"\w+", text.lower().replace("_", " ")))


def load():
    events = []
    if FILE.exists():
        for number, line in enumerate(FILE.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                stop(f"{FILE} line {number} is not valid JSON. Repair it; nothing was written.")
    return sorted(events, key=lambda e: e["at"])


def save(event):
    for value in event.values():
        if isinstance(value, str) and any(re.search(p, value) for p in SECRETS):
            stop("this text looks like it contains a secret. Nothing was written.")
    event = {"at": dt.datetime.now(dt.timezone.utc).isoformat(), **event}
    HERE.mkdir(exist_ok=True)
    with FILE.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def days_of(events, kind):
    return sorted({e["day"] for e in events if e["type"] == "mistake" and e["kind"] == kind})


def kinds_of(events):
    return sorted({e["kind"] for e in events if e["type"] == "mistake"})


def is_open(events, kind):
    """Open: seen on two or more days, and no new method since the latest day began."""
    days = days_of(events, kind)
    if len(days) < 2:
        return False
    since = min(e["at"] for e in events
                if e["type"] == "mistake" and e["kind"] == kind and e["day"] == days[-1])
    return not any(e["type"] == "method" and e["kind"] == kind and e["at"] > since for e in events)


def cmd_init(_):
    HERE.mkdir(exist_ok=True)
    profile = HERE / "profile.md"
    if not profile.exists():
        profile.write_text(PROFILE, encoding="utf-8")
    FILE.touch()
    print(f"Ready: {FILE} and {profile}")


def cmd_mistake(a):
    events, today = load(), dt.date.today()
    try:
        day = dt.date.fromisoformat(a.day) if a.day else today
    except ValueError:
        stop("--day must be YYYY-MM-DD.")
    if day > today:
        stop("--day is in the future.")
    kind = slug(a.kind)
    if not kind:
        stop("--kind is empty.")
    known = kinds_of(events)
    save({"type": "mistake", "kind": kind, "day": day.isoformat(), "what": a.what, "rule": a.rule})
    if kind not in known and known:
        print("New kind. Existing kinds, in case the cause is the same: " + ", ".join(known))
    events = load()
    count = len(days_of(events, kind))
    print(f"{kind}: {count} different day(s): {', '.join(days_of(events, kind))}")
    if not is_open(events, kind):
        print("DO: repair it and keep to the rule." if count == 1
              else "Already handled for the latest day: the new method is recorded.")
    elif count == 2:
        print("DO: the rule did not hold. Change the method, then record it with 'method'.")
    else:
        print("DO: the new method failed too. Look for the cause higher up, take it to the user "
              "with your advice, then record the decision with 'method'.")


def cmd_method(a):
    events, kind = load(), slug(a.kind)
    if kind not in kinds_of(events):
        stop(f"unknown kind '{kind}'. Known: {', '.join(kinds_of(events)) or 'none'}")
    old = {norm(e["rule"]) for e in events if e["type"] == "mistake" and e["kind"] == kind}
    old |= {norm(e["change"]) for e in events if e["type"] == "method" and e["kind"] == kind}
    if norm(a.change) in old:
        stop("this is the rule or method that already failed. Change it.")
    save({"type": "method", "kind": kind, "guard": a.guard, "change": a.change})
    print(f"{kind}: new method recorded ({a.guard}). Test it on the case that failed.")


def cmd_tried(a):
    if a.where == "live" and not (a.reason and a.undo):
        stop("a live test is a choice: give --reason (why a copy is not enough) and --undo (how to go back).")
    if not a.changed:
        for e in load():
            same = (e["type"] == "tried" and e["result"] == "failed"
                    and norm(e["problem"]) == norm(a.problem) and norm(e["way"]) == norm(a.way))
            if same:
                stop(f"this way already failed ({e['at'][:10]}): {e['why']}. "
                     "Try another way, or say what is different with --changed.")
    event = {"type": "tried", "problem": a.problem, "way": a.way, "result": a.result,
             "why": a.why, "where": a.where}
    event.update({k: getattr(a, k) for k in ("reason", "undo", "changed") if getattr(a, k)})
    save(event)
    print("Recorded.")


def cmd_look(a):
    words = norm(" ".join(a.words)).split()
    hits = []
    for e in load():
        text = norm(" ".join(str(v) for k, v in e.items() if k not in ("at", "type")))
        score = sum(w in text for w in words)
        if score:
            hits.append((score, e))
    hits.sort(key=lambda h: (-h[0], h[1]["at"]))
    for _, e in hits[:a.limit]:
        when = e.get("day", e["at"][:10])
        if e["type"] == "tried":
            print(f"{when} TRIED [{e['result']}] {e['problem']}: {e['way']} -> {e['why']}")
        elif e["type"] == "mistake":
            print(f"{when} MISTAKE {e['kind']}: {e['what']} -> rule: {e['rule']}")
        else:
            print(f"{when} METHOD {e['kind']} ({e['guard']}): {e['change']}")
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


def cmd_report(_):
    events = load()
    kinds = kinds_of(events)
    back = [k for k in kinds if len(days_of(events, k)) > 1]
    tried = [e for e in events if e["type"] == "tried"]
    print("| Kind | Different days | Last seen | Current method | Open |\n|---|---|---|---|---|")
    for kind in sorted(kinds, key=lambda k: (-len(days_of(events, k)), k)):
        text = [e.get("change") or e.get("rule") for e in events if e.get("kind") == kind][-1]
        changes = [e["change"] for e in events if e["type"] == "method" and e["kind"] == kind]
        text = (changes[-1] if changes else text).replace("|", "/").replace("\n", " ")
        days = days_of(events, kind)
        print(f"| {kind} | {len(days)} | {days[-1]} | {text} | {'yes' if is_open(events, kind) else 'no'} |")
    print(f"\nKinds of mistake: {len(kinds)}. Came back on another day: {len(back)}. "
          f"Ways tried: {len(tried)}, failed: {sum(e['result'] == 'failed' for e in tried)}.")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create .twice-shy/").set_defaults(run=cmd_init)
    m = sub.add_parser("mistake", help="record a mistake and count its days")
    m.add_argument("--kind", required=True)
    m.add_argument("--what", required=True)
    m.add_argument("--rule", required=True)
    m.add_argument("--day", help="YYYY-MM-DD, only for a past day you can prove")
    m.set_defaults(run=cmd_mistake)
    c = sub.add_parser("method", help="record the new method for a mistake that came back")
    c.add_argument("--kind", required=True)
    c.add_argument("--guard", required=True, choices=["check", "script", "template", "source", "process"])
    c.add_argument("--change", required=True)
    c.set_defaults(run=cmd_method)
    t = sub.add_parser("tried", help="record a way you tried")
    for name in ("problem", "way", "why"):
        t.add_argument("--" + name, required=True)
    t.add_argument("--result", required=True, choices=["worked", "failed", "unclear"])
    t.add_argument("--where", required=True, choices=["copy", "live", "read-only"])
    for name in ("reason", "undo", "changed"):
        t.add_argument("--" + name)
    t.set_defaults(run=cmd_tried)
    k = sub.add_parser("look", help="search mistakes, methods and ways tried")
    k.add_argument("words", nargs="+")
    k.add_argument("--limit", type=int, default=15)
    k.set_defaults(run=cmd_look)
    sub.add_parser("check", help="exit 1 if a returned mistake has no new method").set_defaults(run=cmd_check)
    sub.add_parser("report", help="table and totals").set_defaults(run=cmd_report)
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
