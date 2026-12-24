#!/usr/bin/env python3
"""Wrong Once done: agree on what "done" means before the work, as checks that can fail.

  start  name the task          add   one thing that must be true, with a command or a thing to look at
  run    run the commands       seen  record what you saw for a thing to look at
  goal   the same agreement as a line for the official /goal command of Claude Code
  close  only when all is green (or --give-up with the reason)
Data: .wrong-once/done.json. Standard library only, no network. `run` executes the commands in that
file: read them first when the file came from someone else.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402


def read(folder):
    """The open agreement, or None."""
    try:
        data = json.loads((folder / "done.json").read_text(encoding="utf-8"))
        return data if data.get("open") and isinstance(data.get("points"), list) else None
    except (OSError, ValueError, AttributeError):
        return None


def write(folder, data):
    draft = folder / f"done.{os.getpid()}.tmp"
    draft.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(draft, folder / "done.json")


def changed_at(folder):
    path = folder / "edited"
    return path.stat().st_mtime if path.exists() else 0


def missing(folder):
    """The points that are not proven, or were proven before the last change."""
    data = read(folder)
    if not data:
        return []
    last = changed_at(folder)
    return [(n, p, "changed since the last check" if p["state"] == "green" else p["state"])
            for n, p in enumerate(data["points"], 1) if p["state"] != "green" or p.get("at", 0) < last]


def current():
    data = read(ledger.home())
    if not data:
        ledger.stop("nothing is open. Begin with: done.py start --task \"...\"")
    return data


def cmd_start(a):
    folder = ledger.home()
    if not (folder / "ledger.jsonl").exists():
        ledger.stop("no ledger here. Run 'ledger.py init' first.")
    if read(folder):
        ledger.stop(f"'{read(folder)['task']}' is still open. Close it first.")
    write(folder, {"open": True, "task": a.task, "points": []})
    print("Open. Now add what must be true at the end, before you do the work.")


def cmd_add(a):
    data = current()
    if ledger.weak(a.that):
        ledger.stop("this cannot fail, so it proves nothing. Say what someone would see, count or run.")
    text = " ".join((a.that, a.check or "", a.look or ""))
    if any(ledger.re.search(p, text) for p in ledger.SECRETS):
        ledger.stop("this looks like it contains a secret.")
    point = {"that": a.that, "state": "never checked", "reds": 0, "red_once": False}
    point.update({"check": a.check} if a.check else {"look": a.look})
    data["points"].append(point)
    write(ledger.home(), data)
    print(f"{len(data['points'])}. {a.that}")


def say_red(n, point, evidence):
    print(f"RED {n}. {point['that']}\n  evidence: {evidence}\n"
          "  scope: repair only this. What is green stays as it is.")
    if point["reds"] >= 3:
        print(f"  DO: stop. Red {point['reds']} times in a row: the fault is probably in the plan, not in this piece. "
              "Look at the plan again, or ask the user.")


def cmd_run(a):
    data, folder = current(), ledger.home()
    if not data["points"]:
        ledger.stop("there is nothing to check yet: add a point.")
    for n, p in enumerate(data["points"], 1):
        if a.only and n not in a.only:
            continue
        if "check" not in p:
            if p["state"] != "green" or p.get("at", 0) < changed_at(folder):
                print(f"LOOK {n}. {p['that']}\n  open: {p['look']}, then: done.py seen {n} --saw \"...\"")
            else:
                print(f"GREEN {n}. {p['that']}")
            continue
        began = time.time()
        try:
            r = subprocess.run(p["check"], shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=a.seconds)
            ok, words = r.returncode == 0, (r.stdout + "\n" + r.stderr).split("\n")
            evidence = f"exit {r.returncode}; " + " | ".join(w.strip() for w in words if w.strip())[-400:]
        except subprocess.TimeoutExpired:
            ok, evidence = False, f"no answer in {a.seconds} seconds"
        p.update(state="green" if ok else "red", at=began, reds=0 if ok else p["reds"] + 1, red_once=p["red_once"] or not ok)
        if ok:
            print(f"GREEN {n}. {p['that']}" + ("" if p["red_once"] else "  (never seen red: are you sure that it can fail?)"))
        else:
            say_red(n, p, evidence)
    write(folder, data)
    if missing(folder):
        raise SystemExit(1)


def cmd_seen(a):
    data = current()
    if not 1 <= a.number <= len(data["points"]):
        ledger.stop(f"there is no point {a.number}.")
    point = data["points"][a.number - 1]
    if "check" in point:
        ledger.stop("this point has a command. Use run.")
    if ledger.weak(a.saw):
        ledger.stop("'no errors' and 'looks good' are not evidence. Write what you saw: words, numbers, address, time.")
    ok = not a.wrong
    point.update(state="green" if ok else "red", at=time.time(), saw=a.saw, reds=0 if ok else point["reds"] + 1,
                 red_once=point["red_once"] or not ok)
    write(ledger.home(), data)
    print(f"GREEN {a.number}. {point['that']}") if ok else say_red(a.number, point, a.saw)


def cmd_status(_):
    data = current()
    left = {n: why for n, _, why in missing(ledger.home())}
    print(data["task"])
    for n, p in enumerate(data["points"], 1):
        print(f"  {'open ' if n in left else 'GREEN'} {n}. {p['that']}" + (f" ({left[n]})" if n in left else ""))


def cmd_goal(a):
    """/goal keeps the agent working, but its judge only reads the chat. Here the proof is a command's output."""
    data = current()
    if not data["points"]:
        ledger.stop("there is nothing to check yet: add a point.")
    print(f"/goal The output of 'python {Path(__file__).resolve().as_posix()} run', run after the last change, shows GREEN for all "
          f"{len(data['points'])} points of '{' '.join(data['task'].split())}' and no RED or LOOK. The points are not edited or removed to get there. "
          f"Stop after {a.turns} turns and say what is missing.")


def cmd_close(a):
    data, left = current(), missing(ledger.home())
    if (left or not data["points"]) and not a.give_up:
        ledger.stop("not done: " + ("; ".join(f"{n}. {p['that']} ({why})" for n, p, why in left) or "nothing was agreed")
                    + ". Finish it, or close with --give-up and the reason, and tell the user.")
    data.update(open=False, gave_up=a.give_up or "")
    write(ledger.home(), data)
    print("Closed without proof. Tell the user what is missing." if a.give_up else f"Done: {len(data['points'])} point(s), all proven.")


def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("start")
    c.add_argument("--task", required=True)
    c.set_defaults(run=cmd_start)
    c = sub.add_parser("add")
    c.add_argument("--that", required=True, help="what must be true at the end")
    group = c.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", help="a command that fails when it is not true")
    group.add_argument("--look", help="what to open and look at, when no command can tell")
    c.set_defaults(run=cmd_add)
    c = sub.add_parser("run")
    c.add_argument("--only", nargs="+", type=int, metavar="N")
    c.add_argument("--seconds", type=int, default=600)
    c.set_defaults(run=cmd_run)
    c = sub.add_parser("seen")
    c.add_argument("number", type=int)
    c.add_argument("--saw", required=True)
    c.add_argument("--wrong", action="store_true", help="what you saw is not what was agreed")
    c.set_defaults(run=cmd_seen)
    sub.add_parser("status").set_defaults(run=cmd_status)
    c = sub.add_parser("goal")
    c.add_argument("--turns", type=int, default=8)
    c.set_defaults(run=cmd_goal)
    c = sub.add_parser("close")
    c.add_argument("--give-up", metavar="WHY")
    c.set_defaults(run=cmd_close)
    a = p.parse_args(argv)
    a.run(a)


if __name__ == "__main__":
    main()
