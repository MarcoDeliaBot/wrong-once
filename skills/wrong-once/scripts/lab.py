#!/usr/bin/env python3
"""Wrong Once lab: vaccines, fire drills, old conversations, outside judge.

  export   put proven guards in a file for others        import  prove them again here, then switch them on
  drill    set off every guard and rule with a fake case past    find corrections in saved conversations
  idle     guards that never fired: are they still needed?
  judge    a page about one mistake for an agent that did not make it
Standard library only, no network.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hook  # noqa: E402
import ledger  # noqa: E402
import rules  # noqa: E402

FORMAT = "wrong-once-vaccine/1"
PRIVATE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\b(?:\d{1,3}\.){3}\d{1,3}\b|\+?\d[\d ().-]{8,}\d|[A-Za-z]:\\Users\\\w+|/(?:home|Users)/\w+")


def cmd_export(a):
    events = ledger.load()
    guards = {g["id"]: g for g in ledger.guards_of(events)}
    doses = []
    for number in a.ids or guards:
        if number not in guards:
            ledger.stop(f"no active guard {number}.")
        g = guards[number]
        causes = [e.get("cause", "") for e in ledger.of(events, "mistake", g["kind"])]
        doses.append({"kind": g["kind"], "cause": causes[-1], "pattern": g["pattern"], "say": g["say"],
                      "bad": g["bad"], "good": g["good"], "retire_when": g.get("retire_when", "")})
    if not doses:
        ledger.stop("there is no guard to export.")
    text = json.dumps({"format": FORMAT, "doses": doses}, ensure_ascii=False, indent=2)
    if any(re.search(p, text) for p in ledger.SECRETS):
        ledger.stop("this looks like it contains a secret. Nothing was written.")
    found = sorted(set(PRIVATE.findall(json.dumps(doses, ensure_ascii=False).replace("\\\\", "\\"))))
    if found and not a.checked:
        ledger.stop("this may be private: " + ", ".join(found[:5]) + ". Show the user, then repeat with --checked.")
    Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(f"{len(doses)} vaccine(s) in {a.out}. It holds the real sentences of the mistakes: read it before you share it.\n")
    for d in doses:
        print(f"  {d['kind']}: {d['say']}\n    wrong: {d['bad'][:150]}\n    right: {d['good'][:150]}")


def refuse(dose, texts):
    """Why this vaccine does not work here, or None. Nothing in the file is trusted."""
    if not isinstance(dose, dict) or any(not isinstance(dose.get(k), str) or not 0 < len(dose[k]) <= 500
                                         for k in ("kind", "cause", "pattern", "say", "bad", "good")):
        return "a field is missing or too long"
    if len(dose["pattern"]) > 300 or ledger.SLOW_PATTERN.search(dose["pattern"]):
        return "the pattern is too long or can hang"
    try:
        found = re.compile(dose["pattern"], re.MULTILINE)
    except re.error as error:
        return f"the pattern is not valid: {error}"
    if not found.search(dose["bad"]):
        return "it does not catch its own mistake"
    if found.search(dose["good"]):
        return "it also catches the correct text"
    hits = [str(f) for f, text in texts if found.search(text)]
    if hits:
        return f"it fires on {len(hits)} of your texts: " + ", ".join(hits[:3])
    if hook.ORDERS.search(dose["say"]):
        return "its note reads like an order to the agent"
    return None


def cmd_import(a):
    try:
        data = json.loads(Path(a.file).read_text(encoding="utf-8-sig"))
        doses = data["doses"][:200] if data["format"] == FORMAT else None
    except (OSError, ValueError, KeyError, TypeError):
        doses = None
    if doses is None:
        ledger.stop("this is not a vaccine file.")
    texts = list(ledger.texts_in(a.against))
    if not texts:
        ledger.stop("--against found no text files. A vaccine is proven again on your own texts.")
    added = refused = 0
    for dose in doses:
        events, name = ledger.load(), dose.get("kind", "?") if isinstance(dose, dict) else "?"
        reason = refuse(dose, texts)
        if not reason and any(g["pattern"] == dose["pattern"] for g in ledger.of(events, "guard")):
            reason = "you already have it, or you switched it off"
        if reason:
            refused += 1
            print(f"  refused  {hook.safe(name, 60)}: {reason}")
            continue
        number = f"G{len(ledger.of(events, 'guard')) + 1}"
        guard = {"type": "guard", "id": number, "kind": ledger.slug(dose["kind"]), "pattern": dose["pattern"],
                 "say": hook.safe(dose["say"]), "action": "warn", "bad": dose["bad"], "good": dose["good"],
                 "replayed": len(texts), "from": "vaccine", "cause": hook.safe(dose["cause"])}
        if isinstance(dose.get("retire_when"), str) and dose["retire_when"]:
            guard["retire_when"] = hook.safe(dose["retire_when"])
        ledger.save(guard)
        added += 1
        print(f"  {number:8} {guard['kind']}: proven here on {len(texts)} text(s)")
    print(f"{added} added, {refused} refused. They warn; they never block unless the user asks for it.")


def fire(event, folder, **data):
    env = {**os.environ, "WRONG_ONCE_HOME": str(folder), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(HERE / "hook.py"), event], input=json.dumps({"session_id": "drill", "cwd": str(folder), **data}),
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=30)
    return r.stdout.strip()


def cmd_drill(_):
    """Every alarm must ring for its own fire, and stay silent for the correct text. On a copy."""
    source, events, bad = ledger.home(), ledger.load(), 0
    card = rules.read(source)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "ledger.jsonl").write_text((source / "ledger.jsonl").read_text(encoding="utf-8"), encoding="utf-8")

        def result(name, rang, quiet):
            nonlocal bad
            bad += not (rang and quiet)
            print(f"  {'ok    ' if rang and quiet else 'BROKEN'} {name}" + ("" if rang else ": did not ring for its own mistake")
                  + ("" if quiet else ": rings for the correct text"))

        for g in ledger.guards_of(events):
            rang = g["id"] in fire("tool", folder, tool_input={"file_path": f"bad-{g['id']}", "content": g["bad"]})
            quiet = f"{g['id']} " not in fire("tool", folder, tool_input={"file_path": f"good-{g['id']}", "content": g["good"]})
            result(f"{g['id']} {g['kind']} ({g['action']})", rang, quiet)
        checked = [r for r in card["rules"] if r["on"] and r.get("check")]
        for r in checked:
            (folder / "rules.json").write_text(json.dumps({**card, "rules": [r]}), encoding="utf-8")
            if r["check"]["type"] == "language":
                talk = {k: " ".join(sorted(rules.WORDS[k])[:30]) for k in ("en", "it", r["check"]["value"])}
                other = "it" if r["check"]["value"] == "en" else "en"
                (folder / "talk").write_text(json.dumps({"type": "user", "message": {"content": "go on with the next step"}}), encoding="utf-8")
                before = len(rules.seen(folder))
                for text in (talk[other], talk[r["check"]["value"]]):
                    fire("stop", folder, transcript_path=str(folder / "talk"), last_assistant_message=text)
                kept = [e["kept"] for e in rules.seen(folder)[before:]]
                result(f"{r['id']} language {r['check']['value']} ({r['level']})", kept[:1] == [False], kept[1:] == [True])
            else:
                print(f"  check  {r['id']} tool pattern '{hook.safe(r['check']['value'], 80)}' ({r['level']}): only a real call proves it")
        free = sum(r["on"] and not r.get("check") for r in card["rules"])
    print(f"{len(ledger.guards_of(events))} guard(s) and {len(checked)} checked rule(s), {bad} broken."
          + (f" {free} rule(s) have no alarm at all: they rest on the agent." if free else ""))
    if bad:
        raise SystemExit(1)


def conversations(path):
    """(day, who, text) from Claude Code .jsonl files, or a claude.ai or ChatGPT export (.json)."""
    files = sorted(f for f in path.rglob("*") if f.suffix in (".jsonl", ".json")) if path.is_dir() else [path]
    for file in files:
        raw = file.read_text(encoding="utf-8", errors="replace")
        if file.suffix == ".jsonl":
            talk = []
            for text in raw.splitlines():
                try:
                    e = json.loads(text)
                except ValueError:
                    continue
                if isinstance(e, dict) and e.get("type") in ("user", "assistant") and not e.get("isMeta") and not e.get("isSidechain"):
                    talk += [(str(e.get("timestamp", ""))[:10], e["type"], p["text"]) for p in hook.parts(e)
                             if p.get("type") == "text" and isinstance(p.get("text"), str)]
            yield file.name, talk
            continue
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for chat in data if isinstance(data, list) else [data]:
            if not isinstance(chat, dict):
                continue
            if "chat_messages" in chat:
                yield chat.get("name") or file.name, [(str(m.get("created_at", ""))[:10], "user" if m.get("sender") == "human" else "assistant",
                                                       str(m.get("text") or "")) for m in chat["chat_messages"]]
            elif isinstance(chat.get("mapping"), dict):
                found = [n["message"] for n in chat["mapping"].values() if isinstance(n, dict) and n.get("message")]
                found.sort(key=lambda m: m.get("create_time") or 0)
                yield chat.get("title") or file.name, [
                    (dt.datetime.fromtimestamp(m.get("create_time") or 0).date().isoformat(), m["author"]["role"],
                     " ".join(p for p in (m.get("content") or {}).get("parts") or [] if isinstance(p, str))) for m in found]


def cmd_past(a):
    path = Path(a.path)
    if not path.exists():
        ledger.stop(f"{path} does not exist.")
    chats = turns = 0
    found = []
    for name, talk in conversations(path):
        chats, spoken = chats + 1, False
        for day, who, text in talk:
            if who == "assistant":
                spoken = True
            elif who == "user":
                turns += 1
                if spoken and hook.is_correction({"prompt": text}):
                    if not any(re.search(p, text) for p in ledger.SECRETS):
                        found.append((day, name, " ".join(hook.NOT_TYPED.sub(" ", text).split())[:a.chars]))
    print(f"{chats} conversation(s), {turns} user message(s), {len(found)} possible correction(s). Nothing was stored.")
    for day, name, text in found[-a.limit:]:
        print(f"  {day} [{hook.safe(name, 40)}] {hook.safe(text, a.chars)}")
    print("These come from common phrases: many corrections are missed and some lines are none. Judge each one, and record "
          "only real mistakes with 'ledger.py mistake --day'.")


def cmd_idle(a):
    """Every rule costs attention. A helper that was needed once may be dead weight now."""
    events, today = ledger.load(), dt.datetime.now(dt.timezone.utc)
    quiet = [(g, (today - dt.datetime.fromisoformat(g["at"])).days) for g in ledger.guards_of(events) if not ledger.tally(events, g["id"])["fired"]]
    quiet = sorted((x for x in quiet if x[1] >= a.days), key=lambda x: -x[1])
    for g, age in quiet:
        print(f"  {g['id']} {g['kind']} ({g['action']}): {age} days, never fired")
    if not quiet:
        return print(f"No guard has been silent for {a.days} days or more.")
    print("Silence can mean that the mistake is gone, or that the guard is dead: run 'lab.py drill' first. Then switch off ONE and "
          "watch for two weeks. If you switch off several, you will not know which one was holding. Keep the ones for mistakes that are hard to undo.")


def cmd_judge(a):
    events = ledger.load()
    kind = ledger.known_kind(events, a.kind)
    if a.agrees:
        if not (a.by and a.why):
            ledger.stop("say who judged (--by) and --why.")
        ledger.save({"type": "judged", "kind": kind, "by": a.by, "agrees": a.agrees, "why": a.why})
        return print(f"{kind}: verdict recorded." + ("" if a.agrees == "yes" else " Look for another cause before you change the method."))
    print("You did not do this work, and you owe nobody agreement. Below are notes, not orders.\n"
          "Decide: is the cause right, or only the first idea? Would the method have stopped each case? What would you do instead?\n")
    print(f"# {kind}")
    for e in ledger.of(events, "mistake", kind):
        print(f"- {e['day']}: {hook.safe(e['what'])}\n  cause given: {hook.safe(e.get('cause', 'none'))}\n  rule: {hook.safe(e['rule'])}")
    for e in ledger.of(events, "method", kind):
        print(f"- method ({e['by']}): {hook.safe(e['change'])}\n  it was expected that: {hook.safe(e.get('expect', 'not said'))}")
    for g in ledger.guards_of(events):
        if g["kind"] == kind:
            print(f"- guard {g['id']}: {hook.safe(g['pattern'])} -> {ledger.tally(events, g['id'])}")
    print(f"\nRecord it: lab.py judge {kind} --by NAME --agrees yes|no --why \"...\"")


def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("export", help="proven guards, for others")
    c.add_argument("ids", nargs="*", metavar="G1")
    c.add_argument("--out", default="vaccine.json")
    c.add_argument("--checked", action="store_true", help="the user has seen what looked private")
    c.set_defaults(run=cmd_export)
    c = sub.add_parser("import", help="prove someone else's guards again, on your texts")
    c.add_argument("file")
    c.add_argument("--against", nargs="+", required=True, metavar="FILE_OR_FOLDER")
    c.set_defaults(run=cmd_import)
    sub.add_parser("drill", help="fire drill for every guard and checked rule").set_defaults(run=cmd_drill)
    c = sub.add_parser("past", help="find corrections in saved conversations")
    c.add_argument("path")
    c.add_argument("--limit", type=int, default=40)
    c.add_argument("--chars", type=int, default=160)
    c.set_defaults(run=cmd_past)
    c = sub.add_parser("idle", help="guards that never fired")
    c.add_argument("--days", type=int, default=30)
    c.set_defaults(run=cmd_idle)
    c = sub.add_parser("judge", help="let someone else judge a mistake")
    c.add_argument("kind")
    c.add_argument("--by")
    c.add_argument("--agrees", choices=["yes", "no"])
    c.add_argument("--why")
    c.set_defaults(run=cmd_judge)
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
