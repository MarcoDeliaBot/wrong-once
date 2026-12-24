#!/usr/bin/env python3
"""Wrong Once rules: a card anyone can edit by hand, in the board, or here.

Data: .wrong-once/rules.json. Levels: hard (never bend), flexible (may bend, but say why),
trial (only observed, until it proves itself). Standard library only, no network.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

LEVELS = {"hard": "Never bend these", "flexible": "Follow these; if you must bend one, say so and why",
          "trial": "On trial: follow them, they are being observed"}
OWNERS = ("user", "agent", "night", "import")
FIELDS = {"id", "on", "level", "text", "instead", "why", "except", "until", "by", "check"}
CHECKS = {"language", "tool"}
NIGHT = {"on": False, "from": "01:00", "to": "06:00", "questions": 2, "minutes": 15}
WORDS = {
    "en": "the and is are was with this that you have not for from will can it of to in on be your which has when there they",
    "it": "il lo la gli le di che è e un una per con non sono ho hai del della nel alla questo questa anche più come se ma dei ora",
    "es": "el los las de que es y un una por con no son he del al este esta también más como si pero para lo se muy está",
    "fr": "le les des de que est et un une pour avec ne pas sont du au ce cette aussi plus comme si mais dans vous nous je il",
    "de": "der die das und ist sind war mit nicht für von ein eine ich du sie es auf zu im den dem auch wie wenn aber noch",
    "pt": "o os as de que é e um uma por com não são do da no na este esta também mais como se mas para você está ao",
}
WORDS = {k: set(v.split()) for k, v in WORDS.items()}
NAMES = {"en": r"english|ingles\w*|inglés|anglais|englisch|inglês", "it": r"italian\w*|italien\w*",
         "es": r"spanish|spagnol\w*|español|espagnol|spanisch|espanhol", "fr": r"french|frances\w*|francés|français\w*|französisch|francês",
         "de": r"german\w*|tedesc\w*|alemán|allemand|deutsch|alemão", "pt": r"portug\w+"}
# A rule must be clear to someone who never saw the chat.
NEEDS_CHAT = re.compile(r"""(?ix)\b(?:as\ (?:i|we)\ (?:said|discussed|agreed)|as\ (?:above|before|usual)|like\ (?:last\ time|before)|the\ (?:above|previous)\ one
    |do\ better|be\ (?:more\ )?careful|this\ time|come\ (?:ti\ )?(?:ho|abbiamo)\ detto|come\ (?:sopra|prima|al\ solito)|stavolta|questa\ volta
    |fai\ meglio|st(?:ai|are)\ (?:più\ )?attent\w+|como\ (?:antes|te\ dije)|wie\ (?:besprochen|vorher)|comme\ (?:avant|convenu))\b""")


def goldfish(text):
    """Why a reader without the chat could not follow this, or None."""
    found = NEEDS_CHAT.search(text)
    if found:
        return f"'{found.group(0)}' means nothing to someone who never saw this chat. Say exactly what to do."
    if len(re.findall(r"\w+", text)) < 3:
        return "fewer than three words. Say what to do, and with what."
    return None


def language(text):
    """The language of a text, or None when it is short or mixed."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    if len(words) < 12:
        return None
    score = Counter({k: sum(w in v for w in words) for k, v in WORDS.items()}).most_common(2)
    return score[0][0] if score[0][1] >= len(words) * 0.12 and score[0][1] >= score[1][1] * 1.4 else None


def problem(rule):
    """What is wrong with this rule, or None."""
    if not isinstance(rule, dict) or set(rule) - FIELDS:
        return "unknown fields: " + ", ".join(sorted(set(rule) - FIELDS)) if isinstance(rule, dict) else "not an object"
    if not re.fullmatch(r"R\d+", str(rule.get("id", ""))):
        return "id must look like R1"
    if rule.get("level") not in LEVELS or not isinstance(rule.get("on"), bool) or rule.get("by") not in OWNERS:
        return "level is hard, flexible or trial; on is true or false; by is " + ", ".join(OWNERS)
    for key in ("text", "instead", "why", "except", "until"):
        value = rule.get(key, "")
        if not isinstance(value, str) or len(value) > 500:
            return f"{key} must be a text of at most 500 characters"
        if any(re.search(p, value) for p in ledger.SECRETS):
            return f"{key} looks like it contains a secret"
    if not rule.get("text", "").strip():
        return "text is empty"
    check = rule.get("check")
    if check:
        if not isinstance(check, dict) or check.get("type") not in CHECKS or not isinstance(check.get("value"), str):
            return "check needs type (language or tool) and value"
        if check["type"] == "language" and check["value"] not in WORDS:
            return "language must be one of " + ", ".join(WORDS)
        if check["type"] == "tool":
            try:
                re.compile(check["value"])
            except re.error as error:
                return f"the tool pattern is not valid: {error}"
            if ledger.SLOW_PATTERN.search(check["value"]) or len(check["value"]) > 300:
                return "the tool pattern is too long or can hang"
    if rule["level"] == "hard" and rule["by"] != "user":
        return "only the user makes a rule hard: approve it first (by: user)"
    return None


def read(folder=None):
    path = (folder or ledger.home()) / "rules.json"
    if not path.exists():
        return {"rev": 0, "night": dict(NIGHT), "rules": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data["night"] = {**NIGHT, **data.get("night", {})}
        data.setdefault("rev", 0)
        problems = check_all(data)
    except (ValueError, TypeError, AttributeError, KeyError) as error:
        problems = [str(error)]
    if problems:
        ledger.stop(f"{path} needs a repair; nothing was changed: " + "; ".join(problems[:3]))
    return data


def check_all(data):
    rules = data["rules"]
    found = [f"{r.get('id', '?') if isinstance(r, dict) else '?'}: {p}" for r in rules for p in [problem(r)] if p]
    ids = [r["id"] for r in rules if isinstance(r, dict) and "id" in r]
    found += [f"{i} is there twice" for i, n in Counter(ids).items() if n > 1]
    night = data["night"]
    if set(night) != set(NIGHT) or not isinstance(night["on"], bool):
        found.append("night needs on, from, to, questions, minutes")
    elif not all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(night[k])) for k in ("from", "to")):
        found.append("night hours look like 01:00")
    elif not all(isinstance(night[k], int) and 1 <= night[k] <= top for k, top in (("questions", 10), ("minutes", 120))):
        found.append("night: 1 to 10 questions, 1 to 120 minutes")
    return found


def write(data, folder=None):
    """Save the card. The one before it stays in rules.previous.json."""
    problems = check_all(data)
    if problems:
        ledger.stop("; ".join(problems[:3]))
    folder = folder or ledger.home()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "rules.json"
    data = {"rev": data["rev"] + 1, "night": data["night"], "rules": data["rules"]}
    if path.exists():
        (folder / "rules.previous.json").write_bytes(path.read_bytes())
    draft = folder / f"rules.{os.getpid()}.tmp"
    draft.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(draft, path)
    return data


def next_id(rules):
    return f"R{max([int(r['id'][1:]) for r in rules], default=0) + 1}"


def line(rule):
    parts = [rule["text"].strip().rstrip(".") + "."]
    for key, name in (("instead", "Do this instead"), ("except", "Except"), ("why", "Why"), ("until", "Until")):
        if rule.get(key, "").strip():
            parts.append(f"{name}: {rule[key].strip().rstrip('.')}.")
    return " ".join(parts)


def as_text(rules, clean=str):
    out = []
    for level, title in LEVELS.items():
        mine = [r for r in rules if r["on"] and r["level"] == level]
        if mine:
            out += [f"{title}:"] + [f"- [{r['id']}] {clean(line(r))}" for r in mine] + [""]
    return "\n".join(out).strip()


# --- what happened: one line per occasion, in occasions.jsonl ---

def seen(folder):
    path = folder / "occasions.jsonl"
    out = []
    if path.exists():
        for text in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(text))
            except ValueError:
                continue
    return out


def note(folder, rule, kept, around):
    entry = {"day": dt.date.today().isoformat(), "rule": rule["id"], "kept": kept, "around": sorted(around)}
    with (folder / "occasions.jsonl").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(entry) + "\n")


def study(events, number, enough=5):
    """When does this rule slip? Compares the turns with a circumstance and the turns without it."""
    mine = [e for e in events if e.get("rule") == number]
    slips = sum(not e["kept"] for e in mine)
    rows = []
    for thing in sorted({t for e in mine for t in e.get("around", [])}):
        with_, without = [e for e in mine if thing in e["around"]], [e for e in mine if thing not in e["around"]]
        row = {"thing": thing, "with": len(with_), "slips_with": sum(not e["kept"] for e in with_),
               "without": len(without), "slips_without": sum(not e["kept"] for e in without)}
        row["enough"] = min(len(with_), len(without)) >= enough
        rows.append(row)
    rows.sort(key=lambda r: -(r["slips_with"] / r["with"] - (r["slips_without"] / r["without"] if r["without"] else 0)))
    return {"times": len(mine), "slips": slips, "rows": rows}


# --- commands ---

def pick(data, number):
    rule = next((r for r in data["rules"] if r["id"] == number), None)
    if not rule:
        ledger.stop(f"no rule {number}. Rules: {', '.join(r['id'] for r in data['rules']) or 'none'}")
    return rule


def cmd_add(a):
    data, reason = read(), goldfish(a.text)
    if reason:
        ledger.stop(reason)
    for r in data["rules"]:
        if ledger.norm(r["text"]) == ledger.norm(a.text):
            ledger.stop(f"this is already {r['id']}{'' if r['on'] else ', switched off: use on'}.")
    rule = {"id": next_id(data["rules"]), "on": True, "level": a.level, "text": a.text, "by": a.by}
    rule.update({k: v for k, v in (("instead", a.instead), ("why", a.why), ("except", a.except_), ("until", a.until)) if v})
    if a.language or a.tool:
        rule["check"] = {"type": "language", "value": a.language} if a.language else {"type": "tool", "value": a.tool}
    data["rules"].append(rule)
    write(data)
    print(f"{rule['id']} added ({a.level}). {'It is checked by the hooks.' if 'check' in rule else 'No automatic check: the agent has to follow it.'}")


def cmd_list(_):
    data = read()
    events = seen(ledger.home())
    for r in data["rules"]:
        s = study(events, r["id"])
        count = f"  kept {s['times'] - s['slips']} of {s['times']}" if s["times"] else ""
        print(f"{r['id']} {'ON ' if r['on'] else 'off'} {r['level']:8} {line(r)}{count}")
    print(f"Night research: {'ON' if data['night']['on'] else 'off'}.")


def cmd_switch(a):
    data = read()
    pick(data, a.id)["on"] = a.cmd == "on"
    write(data)
    print(f"{a.id} is {a.cmd}.")


def cmd_level(a):
    data = read()
    rule = pick(data, a.id)
    rule["level"] = a.level
    write(data)
    print(f"{a.id} is now {a.level}.")


def cmd_approve(a):
    data = read()
    rule = pick(data, a.id)
    rule["by"], rule["on"] = "user", True
    write(data)
    print(f"{a.id} approved by the user.")


def cmd_study(a):
    pick(read(), a.id)
    s = study(seen(ledger.home()), a.id)
    print(f"{a.id}: {s['times']} occasion(s), {s['slips']} slip(s).")
    for r in s["rows"]:
        print(f"  {r['thing']}: slipped {r['slips_with']} of {r['with']} with it, {r['slips_without']} of {r['without']} without"
              + ("" if r["enough"] else "  (too few to compare)"))
    if s["slips"]:
        print("These are circumstances, not proof of a cause. Change one, then see whether the slips stop.")


MARK = ("<!-- wrong-once rules: start (made by a tool, edit the card instead) -->", "<!-- wrong-once rules: end -->")
FILES = {"claude": "CLAUDE.md", "agents": "AGENTS.md", "gemini": "GEMINI.md", "cursor": ".cursor/rules/wrong-once.mdc"}


def export(rules, target):
    body = as_text(rules)
    if target == "chat":
        return ("These are my standing rules. Follow them for this whole conversation. If two of them conflict, ask me.\n\n"
                + body + "\n\nBefore each answer, check it against the first group. If you break a rule, say which one.")
    if target == "json":
        return json.dumps({"rules": [{k: v for k, v in r.items() if k not in ("id", "by", "on")} for r in rules if r["on"]]},
                          ensure_ascii=False, indent=2)
    head = "---\ndescription: Standing rules\nalwaysApply: true\n---\n" if target == "cursor" else ""
    return f"{head}{MARK[0]}\n## Standing rules\n\n{body}\n{MARK[1]}"


def cmd_export(a):
    text = export(read()["rules"], a.to)
    if not a.write:
        return print(text)
    if a.to not in FILES:
        ledger.stop("--write works for " + ", ".join(FILES))
    path = Path(a.write)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    block = text[text.index(MARK[0]):]
    if MARK[0] in old and MARK[1] in old:
        new = old[:old.index(MARK[0])] + block + old[old.index(MARK[1]) + len(MARK[1]):]
    else:
        new = old.rstrip() + "\n\n" + block + "\n" if old.strip() else text + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new, encoding="utf-8")
    print(f"Rules written to {path}. The rest of the file is unchanged.")


def cmd_import(a):
    try:
        found = json.loads(Path(a.file).read_text(encoding="utf-8-sig"))["rules"]
    except (OSError, ValueError, KeyError, TypeError):
        ledger.stop("this is not a rules file made with 'export --to json'.")
    data, added = read(), 0
    have = {ledger.norm(r["text"]) for r in data["rules"]}
    for r in found[:100]:
        rule = {**{k: v for k, v in r.items() if k in FIELDS}, "id": next_id(data["rules"]), "on": False, "level": "trial", "by": "import"}
        if problem(rule):
            ledger.stop(f"a rule in this file is not valid: {problem(rule)}. Nothing was imported.")
        if ledger.norm(rule["text"]) not in have:
            have.add(ledger.norm(rule["text"]))
            data["rules"].append(rule)
            added += 1
    write(data)
    print(f"{added} rule(s) imported, switched OFF and on trial. The user reads them and approves the good ones.")


def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("add", help="pin a rule to the card")
    c.add_argument("--text", required=True)
    c.add_argument("--level", choices=LEVELS, default="flexible")
    c.add_argument("--by", choices=OWNERS, default="agent")
    c.add_argument("--instead", help="the way that works, when the text says what not to do")
    c.add_argument("--except", dest="except_")
    c.add_argument("--why")
    c.add_argument("--until", help="when the rule should end")
    group = c.add_mutually_exclusive_group()
    group.add_argument("--language", choices=WORDS, help="check that answers are in this language")
    group.add_argument("--tool", help="pattern of tool names or commands this rule forbids")
    c.set_defaults(run=cmd_add)
    sub.add_parser("list", help="show the card").set_defaults(run=cmd_list)
    for name, run, text in (("on", cmd_switch, "switch a rule on"), ("off", cmd_switch, "switch a rule off"),
                            ("approve", cmd_approve, "the user takes over a proposed rule"),
                            ("study", cmd_study, "when does this rule slip?")):
        c = sub.add_parser(name, help=text)
        c.add_argument("id")
        c.set_defaults(run=run)
    c = sub.add_parser("level", help="hard, flexible or trial")
    c.add_argument("id")
    c.add_argument("level", choices=LEVELS)
    c.set_defaults(run=cmd_level)
    c = sub.add_parser("export", help="the rules for another AI")
    c.add_argument("--to", required=True, choices=[*FILES, "chat", "json"])
    c.add_argument("--write", metavar="FILE", help="put them in this file, between two marks")
    c.set_defaults(run=cmd_export)
    c = sub.add_parser("import", help="rules from someone else, switched off")
    c.add_argument("file")
    c.set_defaults(run=cmd_import)
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
