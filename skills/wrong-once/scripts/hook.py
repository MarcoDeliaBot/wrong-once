#!/usr/bin/env python3
"""Claude Code hooks for Wrong Once: session, prompt, tool, stop.

Reads the hook JSON from stdin and prints at most one JSON object. No network, no model
call, and no user text is stored. Any internal error is silent, so work is never blocked.
Does nothing in a project without a ledger.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

LEDGER = Path(__file__).resolve().parent / "ledger.py"
# A cheap first look at the start of the message. The agent decides whether it is a correction.
CORRECTION = re.compile(r"""(?ix)
    ^\W*(?:no[,.!:;]|nope\b|wrong\b|non\s+[eè]\s+(?:vero|cos[iì]|giusto)|nein[,.!]|non[,.!]|falsch\b|faux\b|errado\b)
  | \b(?:that(?:'s|\ is)\ (?:wrong|not\ (?:right|true|what))|you(?:'re|\ are)\ (?:wrong|mistaken)|not\ what\ i\ (?:asked|said|meant)
      |are\ you\ sure|(?:check|look|verify)\ (?:it\ )?again|double.?check|still\ (?:broken|wrong|not\ working|fails)
      |i\ (?:already\ )?told\ you|you\ (?:did|made)\ (?:it|the\ same\ mistake)\ again|same\ (?:mistake|error)\ again)\b
  | \b(?:ti\ sbagli|hai\ sbagliato|[eè]\ sbagliato|sei\ sicuro|(?:verifica|controlla|ricontrolla)\ (?:meglio|di\ nuovo|ancora)|ricontrolla
      |te\ l['’]ho\ (?:gi[aà]\ )?detto|non\ funziona\ ancora|stesso\ errore)\b
  | \b(?:te\ equivocas|est[aá]\ mal|[¿]?est[aá]s\ seguro|revisa\ (?:otra\ vez|de\ nuevo)|ya\ te\ (?:lo\ )?dije|mismo\ error)\b
  | \b(?:das\ (?:ist|stimmt)\ (?:falsch|nicht)|bist\ du\ sicher|pr[uü]f\ (?:das\ )?noch\ ?mal|immer\ noch\ (?:falsch|kaputt))\b
  | \b(?:tu\ te\ trompes|c['’]est\ faux|es-tu\ s[uû]r|v[eé]rifie\ encore|m[eê]me\ erreur|voc[eê]\ errou|est[aá]\ errado|tem\ certeza)\b
""")

# One call to the ledger, with at most a "cd" before it, and nothing chained after it.
OWN_COMMAND = re.compile(r"""\s*(?:cd\s+(?:"[^"$`]*"|'[^']*'|[^\s;&|`$"']+)\s*&&\s*)?"?(?:[^\s"';&|`$]*[/\\])?"""
                         r"""(?:python[\d.]*|py)(?:\.exe)?"?\s+(?:"[^"$`]*ledger\.py"|[^\s;&|`$"']*ledger\.py)\s[^;&|`$\n]*$""")


def out(event, **fields):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}}))


def state(folder, value=None):
    path = folder / "state.json"
    if value is not None:
        path.write_text(json.dumps(value), encoding="utf-8")
        return value
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def on_session(data, folder):
    events = ledger.load(folder)
    kinds = sorted(ledger.kinds_of(events), key=lambda k: -len(ledger.days_of(events, k)))
    lines = [f"This project keeps a Wrong Once ledger in {folder}. Its skill is wrong-once; its tool is {LEDGER}."]
    lines += [f"OPEN: '{k}' came back on {len(ledger.days_of(events, k))} different days and its method has not changed."
              for k in kinds if ledger.is_open(events, k)]
    lines += [f"Known mistake '{k}' ({len(ledger.days_of(events, k))} day(s)). Current rule: {ledger.current(events, k)}"
              for k in kinds[:8]]
    out("SessionStart", additionalContext="\n".join(lines)[:6000])


def on_prompt(data, folder):
    if CORRECTION.search(str(data.get("prompt", ""))[:400]):
        pending = state(folder)
        pending[str(data.get("session_id"))] = len(ledger.load(folder))
        state(folder, dict(list(pending.items())[-20:]))
        out("UserPromptSubmit", additionalContext=(
            "This message may be a correction of earlier work. In the wrong-once skill, a correction means: open "
            "sources not used before, starting with what the user sees; then record the mistake with ledger.py. "
            "If it is not a correction, 'ledger.py dismiss --why ...' closes this note."))


def on_stop(data, folder):
    pending, key = state(folder), str(data.get("session_id"))
    if key not in pending:
        return
    since = pending.pop(key)
    state(folder, pending)
    if data.get("stop_hook_active"):
        return
    if not any(e["type"] in ("mistake", "tried", "dismiss") for e in ledger.load(folder)[since:]):
        print(json.dumps({"decision": "block", "reason": (
            "The user's message looked like a correction and the Wrong Once ledger has no entry for it. Record it with "
            f"'{LEDGER} mistake', or run '{LEDGER} dismiss --why ...' if it was not one. This note appears once.")}))


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def on_tool(data, folder):
    given = data.get("tool_input") or {}
    # Text being removed by an edit is not text being written.
    text = "\n".join(strings({k: v for k, v in given.items() if k not in ("old_string", "description")}))
    if OWN_COMMAND.match(str(given.get("command", ""))):
        return  # recording a mistake quotes the mistake
    hits = [g for g in ledger.guards_of(ledger.load(folder)) if ledger.matches(g, text)]
    if not hits:
        return
    said = "; ".join(f"{g['id']} {g['kind']}: {g['say']}" for g in hits[:5])
    if any(g["action"] == "block" for g in hits):
        out("PreToolUse", permissionDecision="deny", permissionDecisionReason=f"Wrong Once guard: {said}")
    else:
        out("PreToolUse", additionalContext=f"Wrong Once guard: this repeats a recorded mistake. {said}")


def main():
    try:
        for stream in (sys.stdin, sys.stdout):
            stream.reconfigure(encoding="utf-8")
        data = json.load(sys.stdin)
        folder = ledger.home(data.get("cwd"))
        if (folder / "ledger.jsonl").exists():
            {"session": on_session, "prompt": on_prompt, "stop": on_stop, "tool": on_tool}[sys.argv[1]](data, folder)
    except SystemExit:  # the ledger refused to load: say so once per session, protection is off
        if sys.argv[1:] == ["session"]:
            out("SessionStart", additionalContext="The Wrong Once ledger is damaged, so its guards are off. "
                f"'{LEDGER} check' names the line to repair.")
    except Exception:
        pass


if __name__ == "__main__":
    main()
