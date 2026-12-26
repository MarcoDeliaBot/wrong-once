#!/usr/bin/env python3
"""Wrong Once ledger: counts repeated mistakes, proves guards, remembers failed ways.

Standard library only, no network. Data: .wrong-once/ledger.jsonl in the project,
or the folder named by WRONG_ONCE_HOME. One event per line, append only.
Exit codes: 0 fine, 1 open items or guard matches, 2 refused or wrong use.
"""
import argparse
import datetime as dt
import difflib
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
# (?<![A-Za-z0-9]) and not \b: \b sees no border between a key and an accented letter or an underscore.
SECRETS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?<![A-Za-z0-9])(?:sk|pk|rk)[-_][A-Za-z0-9_-]{16,}",
    r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}",
    r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}",
    r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])",
    r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}",
    r"(?<![A-Za-z0-9])xox[abprs]-[A-Za-z0-9-]{10,}",
    r"(?<![A-Za-z0-9])eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.",
    r"(?i)(?:password|passwd|api[_-]?key|(?<![A-Za-z])(?:secret|token))[\"']?\s*[:=]\s*\S{6,}",
    r"(?i)[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/@]+@",  # a login inside an address
]
ENOUGH_DAYS = 14
ENOUGH_CHANCES = 5  # times the situation came up again and went well
FALSE_ALARMS = 3
SAME_KIND = 0.5
ALLOW_MINUTES = 60
TEXT_FILES = {".html", ".htm", ".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".xml", ".yml", ".yaml", ".toml", ".ini",
              ".css", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".py", ".php", ".rb", ".go", ".rs", ".java", ".sh", ".ps1", ".sql"}
SKIP_FOLDERS = {".git", "node_modules", FOLDER, "__pycache__", ".venv", "venv"}
# A repeated group that repeats inside, like (a+)+, can hang on a long text.
SLOW_PATTERN = re.compile(r"\((?:[^()\\]|\\.)*(?:[+*]|\{\d+,\d*\})(?:[^()\\]|\\.)*\)(?:[+*]|\{\d+,)")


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


def merged(events, kind):
    """The name a kind goes by now. Merges are followed in the order they were made."""
    for e in events:
        if e["type"] == "merge" and e["kind"] == kind:
            kind = e["into"]
    return kind


def load(folder=None):
    path, events = (folder or home()) / "ledger.jsonl", []
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    stop(f"{path} line {number} is not valid JSON. Repair it; nothing was written.")
    events.sort(key=lambda e: e["at"])
    for e in events:
        if e["type"] != "merge" and "kind" in e:
            e["kind"] = merged(events, e["kind"])
    return events


def save(event, folder=None):
    for value in event.values():
        if isinstance(value, str) and any(re.search(p, value) for p in SECRETS):
            stop("this text looks like it contains a secret. Nothing was written.")
    folder = folder or home()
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


def allowance(events, number):
    """An unused, recent permission to let this guard pass once."""
    given = [e for e in of(events, "allow") if e["id"] == number]
    used = sum(e["id"] == number for e in of(events, "allow-used"))
    if len(given) <= used:
        return False
    age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(given[-1]["at"])
    return age <= dt.timedelta(minutes=ALLOW_MINUTES)


def stems(text):
    return {w[:6] for w in norm(text.replace("-", " ").replace("_", " ")).split() if len(w) > 3}


def likeness(kind, cause, other, other_cause):
    """0 to 1. Compares the names by letters, and names plus causes by the words they share."""
    names = difflib.SequenceMatcher(None, kind, other).ratio()
    a, b = stems(kind + " " + cause), stems(other + " " + other_cause)
    shared = len(a & b)
    words = shared / min(len(a), len(b)) if shared >= 2 else 0
    return max(names if names >= 0.8 else 0, words)


def lookalikes(events, kind, cause):
    found = []
    for other in kinds_of(events):
        causes = [e.get("cause", "") for e in of(events, "mistake", other)]
        score = max(likeness(kind, cause, other, c) for c in causes)
        if score >= SAME_KIND:
            found.append((score, other, causes[-1]))
    return sorted(found, reverse=True)


def matches(guard, text):
    return re.search(guard["pattern"], text, re.MULTILINE)


def known_kind(events, text):
    kind = merged(events, slug(text))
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


def texts_in(names):
    """Existing text files, folders included, for the replay of a new guard."""
    for name in names:
        path = Path(name)
        if path.is_dir():
            files = sorted(f for f in path.rglob("*") if f.suffix.lower() in TEXT_FILES and f.is_file()
                           and not SKIP_FOLDERS & set(f.relative_to(path).parts))
        elif path.is_file():
            files = [path]
        else:
            stop(f"--against: {name} does not exist.")
        for file in files:
            if file.stat().st_size <= 2_000_000:
                yield file, file.read_text(encoding="utf-8", errors="replace")


# Silence and confidence are not evidence.
WEAK = re.compile(r"""(?ix)\b(?:looks?\ (?:good|fine|ok|right|correct|nice)|(?:no|without)\ (?:errors?|problems?|issues?|complaints?)|should\ (?:work|be\ fine)
    |seems?\ (?:good|fine|ok|right|to\ work)|(?:it|everything|all)\ (?:works?|is\ (?:fine|ok|good))|(?:i\ am|i['’]m)\ (?:sure|confident)|went\ (?:well|fine)
    |sembra\w*|(?:nessun|senza)\ (?:errore|errori|problem\w+)|tutto\ (?:ok|bene|a\ posto)|dovrebbe\ funzionare|funziona(?:\ tutto)?|va\ bene)\b""")


def weak(text):
    """True when a proof only says that it looks fine."""
    return len(re.findall(r"\w+", text)) < 3 or bool(WEAK.search(text) and len(text.split()) < 9 and not re.search(r"\d", text))


def clear(text):
    """Goldfish test: a rule must make sense to someone who never saw the chat."""
    import rules
    reason = rules.goldfish(text)
    if reason:
        stop(reason)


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
    kind, known = merged(events, slug(a.kind)), kinds_of(events)
    if not kind:
        stop("--kind is empty.")
    clear(a.rule)
    if not a.cause.strip():
        stop("--cause is empty. Why did it happen? If you do not know yet, write what you still have to find out.")
    if kind not in known:
        other = {slug(k) for k in a.not_same_as or []}
        close = [c for c in lookalikes(events, kind, a.cause) if c[1] not in other]
        if close:
            stop("this may be a kind that already exists, and two names would split the count:\n"
                 + "\n".join(f"  {k} (cause: {c or 'not recorded'})" for _, k, c in close[:3])
                 + "\nSame cause: use that --kind. Different cause: repeat with --not-same-as "
                 + " ".join(k for _, k, _ in close))
    save({"type": "mistake", "kind": kind, "day": day.isoformat(), "what": a.what, "cause": a.cause, "rule": a.rule})
    if kind not in known and known:
        print("New kind. Existing kinds, in case the cause is the same: " + ", ".join(known))
    events = load()
    days = days_of(events, kind)
    print(f"{kind}: {len(days)} different day(s): {', '.join(days)}")
    if not is_open(events, kind):
        print("DO: repair it and keep to the rule. If a text pattern can catch it, add a guard."
              if len(days) == 1 else "Already handled for the latest day: the new method is recorded.")
    else:
        bets = [m["expect"] for m in of(events, "method", kind) if m.get("expect")]
        if bets:
            print(f"BET LOST: you expected '{bets[-1]}'")
    if not is_open(events, kind):
        pass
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
    clear(a.change)
    if methods and not a.old_method:
        stop("a method already existed. Find out why it did not stop the mistake: "
             "--old-method too-narrow | not-run | wrong-cause")
    event = {"type": "method", "kind": kind, "by": a.by, "change": a.change, "expect": a.expect}
    if a.old_method:
        event["old_method"] = a.old_method
    if a.retire_when:
        event["retire_when"] = a.retire_when
    save(event)
    print(f"{kind}: new method recorded ({a.by}). Test it on the case that failed.\n"
          f"Your bet: {a.expect} If the mistake comes back, the bet is lost and the method goes.")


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
    if SLOW_PATTERN.search(a.pattern):
        stop("a repeated group contains another repeat, like (a+)+. It can hang on a long text. Write it simpler.")
    if a.undo == "hard" and a.action == "warn":
        stop("a mistake that is hard to undo needs a closed door, not a warning: --action ask or block.")
    if not bad.strip() or not good.strip():
        stop("--bad and --good must not be empty.")
    if not found.search(bad):
        stop("the guard does not catch the text that caused the mistake.")
    if found.search(good):
        stop("the guard also catches the correct text.")
    if a.action != "warn" and not a.against:
        stop(f"a guard that can {a.action} must first run on existing texts: --against FILE_OR_FOLDER ...")
    read, hits = 0, []
    for file, text in texts_in(a.against or []):
        read += 1
        hit = found.search(text)
        if hit:
            piece = " ".join(text[max(0, hit.start() - 30):hit.end() + 30].split())[:120]
            hits.append(f"  {file}:{text.count(chr(10), 0, hit.start()) + 1}: {piece}")
    if a.against and not read:
        stop("--against found no text files. A replay on nothing proves nothing.")
    if len(hits) != a.real_hits:
        stop(f"on the {read} existing text(s) this guard fires in {len(hits)}, and you announced {a.real_hits}:\n"
             + "\n".join(hits[:10]) + "\nIf they are correct texts, narrow the pattern. If each one really holds the "
             f"mistake, repair them, or repeat with --real-hits {len(hits)}.")
    number = f"G{len(of(events, 'guard')) + 1}"
    event = {"type": "guard", "id": number, "kind": kind, "pattern": a.pattern, "say": a.say,
             "action": a.action, "bad": bad[:500], "good": good[:500], "replayed": read}
    if a.retire_when:
        event["retire_when"] = a.retire_when
    save(event)
    print(f"{number} added: catches the original mistake, leaves the correct text alone ({a.action}).")
    print(f"Replayed on {read} existing text(s), {len(hits)} with the real mistake." if read else
          "NOT replayed on existing texts, so its false alarms are unknown. Next time add --against FILE_OR_FOLDER.")


def cmd_retire(a):
    if a.id not in {g["id"] for g in guards_of(load())}:
        stop(f"no active guard {a.id}.")
    save({"type": "retire", "id": a.id, "why": a.why})
    print(f"{a.id} retired.")


def cmd_allow(a):
    guard = next((g for g in guards_of(load()) if g["id"] == a.id), None)
    if not guard:
        stop(f"no active guard {a.id}.")
    if guard["action"] == "warn":
        stop(f"{a.id} only warns, so there is nothing to allow.")
    save({"type": "allow", "id": a.id, "why": a.why})
    print(f"{a.id} lets one action pass within {ALLOW_MINUTES} minutes. The guard stays on.")


def tally(events, number):
    """What happened after this guard fired."""
    results = [e["result"] for e in of(events, "outcome") if e["id"] == number]
    return {"fired": sum(e["id"] == number for e in of(events, "fired")),
            **{r: results.count(r) for r in ("fixed", "kept", "false-alarm")}}


def cmd_outcome(a):
    guard = next((g for g in guards_of(load()) if g["id"] == a.id), None)
    if not guard:
        stop(f"no active guard {a.id}.")
    save({"type": "outcome", "id": a.id, "result": a.result, "why": a.why})
    wrong = tally(load(), a.id)["false-alarm"]
    print(f"{a.id}: {a.result} recorded. False alarms so far: {wrong}.")
    if a.result == "false-alarm" and wrong >= FALSE_ALARMS:
        if guard["action"] == "warn":
            save({"type": "retire", "id": a.id, "why": f"{wrong} false alarms"})
            print(f"DO: {a.id} is switched off after {wrong} false alarms. Write a narrower guard.")
        else:
            print(f"DO: {a.id} can {guard['action']}, so only the user switches it off. Show them the {wrong} false alarms.")


def cmd_went_well(a):
    events = load()
    kind, seen = known_kind(events, a.kind), norm(a.seen)
    if not seen:
        stop("--seen is empty. What did you look at that shows it went well?")
    if weak(a.seen):
        stop("'no errors' and 'looks good' are not evidence. Write what you saw: words, numbers, address, time.")
    today = dt.date.today().isoformat()
    if any(e["day"] == today and norm(e["seen"]) == seen for e in of(events, "went-well", kind)):
        stop("this occasion is already recorded today.")
    save({"type": "went-well", "kind": kind, "day": today, "seen": a.seen})
    print(f"{kind}: {verdict(load(), kind, dt.date.today())}.")


def cmd_merge(a):
    events = load()
    kind, into = known_kind(events, a.kind), known_kind(events, a.into)
    if kind == into:
        stop("these are already the same kind.")
    save({"type": "merge", "kind": kind, "into": into, "why": a.why})
    events = load()
    print(f"{kind} now counts as {into}: {len(days_of(events, into))} different day(s)."
          + (" OPEN: the method must change." if is_open(events, into) else ""))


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


def known_good(events, problem):
    """The latest way that worked for this problem."""
    good = [e for e in of(events, "tried") if e["result"] == "worked" and norm(e["problem"]) == norm(problem)]
    return f"What worked before ({good[-1]['at'][:10]}): {good[-1]['way']}" if good else ""


def cmd_tried(a):
    if a.where == "live" and not (a.reason and a.undo):
        stop("a live test is a choice: give --reason (why a copy is not enough) and --undo (how to go back).")
    if not a.changed:
        for e in of(load(), "tried"):
            if (e["result"] == "failed" and norm(e["problem"]) == norm(a.problem)
                    and norm(e["way"]) == norm(a.way)):
                stop(f"this way already failed ({e['at'][:10]}): {e['why']}. "
                     f"{known_good(load(), a.problem) or 'Try another way'}, or say what is different with --changed.")
    if a.result == "worked" and weak(a.why):
        stop("'no errors' and 'looks good' do not show that it worked. In --why, write what you saw.")
    if a.so:
        if a.result != "worked":
            stop("--so is for what a success taught you. Record a failure without it.")
        clear(a.so)
    event = {"type": "tried", "problem": a.problem, "way": a.way, "result": a.result,
             "why": a.why, "where": a.where}
    event.update({k: getattr(a, k) for k in ("reason", "undo", "changed") if getattr(a, k)})
    save(event)
    print("Recorded.")
    if a.result == "failed" and known_good(load(), a.problem):
        print(known_good(load(), a.problem))
    ways = []
    for e in of(load(), "tried"):
        if norm(e["problem"]) == norm(a.problem):
            ways = [] if e["result"] == "worked" else ways + [norm(e["way"])] * (e["result"] == "failed")
    if a.result == "failed" and len(ways) >= 3:
        print(f"DO: stop. {len(ways)} ways failed in a row. The fault is probably in the plan or in the cause you believe, not in "
              "the next way. Go back to the cause, or show the user what you tried.")
    if a.so:
        import rules
        data = rules.read()
        rule = {"id": rules.next_id(data["rules"]), "on": False, "level": "trial", "by": "agent", "text": a.so,
                "why": f"Learned when this worked: {a.problem}"[:500]}
        if rules.problem(rule):
            stop(rules.problem(rule))
        if norm(a.so) not in {norm(r["text"]) for r in data["rules"]}:
            data["rules"].append(rule)
            rules.write(data)
            print(f"{rule['id']} waits on the card, switched off: {a.so}")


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
            "mistake": lambda: f"MISTAKE {e['kind']}: {e['what']} -> cause: {e.get('cause', 'not recorded')} -> rule: {e['rule']}",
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
    """Did the latest method hold? It needs time and occasions: silence proves nothing."""
    methods = of(events, "method", kind)
    if not methods:
        return "no method yet"
    since = dt.datetime.fromisoformat(methods[-1]["at"]).astimezone().date()
    if any(day > since.isoformat() for day in days_of(events, kind)):
        return "came back"
    waited = (today - since).days
    chances = sum(e["at"] > methods[-1]["at"] for e in of(events, "went-well", kind))
    if waited < ENOUGH_DAYS:
        return f"too early ({waited} of {ENOUGH_DAYS} days, {chances} of {ENOUGH_CHANCES} occasions)"
    if chances < ENOUGH_CHANCES:
        return f"not enough occasions ({chances} of {ENOUGH_CHANCES} in {waited} days)"
    return f"held: {chances} occasions in {waited} days"


def cmd_report(_):
    events, today = load(), dt.date.today()
    kinds, tried = kinds_of(events), of(events, "tried")
    print("| Kind | Different days | Last seen | Current rule or method | Result |\n|---|---|---|---|---|")
    results = []
    for kind in sorted(kinds, key=lambda k: (-len(days_of(events, k)), k)):
        days, result = days_of(events, kind), verdict(events, kind, today)
        results.append(result)
        text = current(events, kind).replace("|", "/").replace("\n", " ")
        judged = of(events, "judged", kind)
        if judged:
            result += f"; outside judge: {'agrees' if judged[-1]['agrees'] == 'yes' else 'DISAGREES'}"
        print(f"| {kind} | {len(days)} | {days[-1]} | {text} | {'OPEN' if is_open(events, kind) else result} |")
    guards = guards_of(events)
    if guards:
        print("\n| Guard | Action | Replayed on | Fired | Fixed after | Kept anyway | False alarms |\n|---|---|---|---|---|---|---|")
        for g in guards:
            n = tally(events, g["id"])
            print(f"| {g['id']} {g['kind']} | {g['action']} | {g.get('replayed', 0)} texts | {n['fired']} | {n['fixed']} "
                  f"| {n['kept']} | {n['false-alarm']} |")
    ends = [(g["id"], g["retire_when"]) for g in guards if g.get("retire_when")]
    ends += [(k, m[-1]["retire_when"]) for k in kinds for m in [of(events, "method", k)] if m and m[-1].get("retire_when")]
    for name, when in ends:
        print(f"Retire {name} when: {when}")
    print(f"\nKinds of mistake: {len(kinds)}. Came back on another day: "
          f"{sum(len(days_of(events, k)) > 1 for k in kinds)}.\n"
          f"Methods that held ({ENOUGH_DAYS}+ days and {ENOUGH_CHANCES}+ occasions): "
          f"{sum(r.startswith('held') for r in results)}. "
          f"Came back anyway: {results.count('came back')}. "
          f"Too early to say: {sum(r.startswith(('too early', 'not enough')) for r in results)}.\n"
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
    c = add("mistake", cmd_mistake, "record a mistake and count its days (--day only for a past day you can prove)",
        ("kind", "what", "cause", "rule"), ("day",))
    c.add_argument("--not-same-as", nargs="+", metavar="KIND")
    c = add("method", cmd_method, "record the new method for a mistake", ("kind", "change", "expect"), ("retire-when",))
    c.add_argument("--by", required=True, choices=["design", "check", "script", "template", "source", "process"])
    c.add_argument("--old-method", choices=["too-narrow", "not-run", "wrong-cause"])
    c = add("guard", cmd_guard, "add a text guard, proven on the original mistake (@file reads a file)",
            ("kind", "pattern", "say", "bad", "good"), ("retire-when",))
    c.add_argument("--action", choices=["warn", "ask", "block"], default="warn")
    c.add_argument("--undo", choices=["easy", "hard"], default="easy", help="how hard the mistake is to undo; hard refuses a mere warning")
    c.add_argument("--against", nargs="+", metavar="FILE_OR_FOLDER", help="existing texts to replay the guard on")
    c.add_argument("--real-hits", type=int, default=0, help="how many of them really hold the mistake")
    c = add("retire", cmd_retire, "switch a guard off", ("why",))
    c.add_argument("id")
    c = add("allow", cmd_allow, "let an ask or block guard pass once, with the user's yes", ("why",))
    c.add_argument("id")
    c = add("outcome", cmd_outcome, "say what a guard's warning was worth", ("why",))
    c.add_argument("id")
    c.add_argument("--result", required=True, choices=["fixed", "kept", "false-alarm"])
    add("went-well", cmd_went_well, "the situation came up again and the mistake did not happen", ("kind", "seen"))
    add("merge", cmd_merge, "two names, one mistake: count them together", ("kind", "into", "why"))
    c = add("scan", cmd_scan, "check files, or - for stdin, against the guards")
    c.add_argument("files", nargs="+")
    c = add("tried", cmd_tried, "record a way you tried", ("problem", "way", "why"), ("reason", "undo", "changed", "so"))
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
