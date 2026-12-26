#!/usr/bin/env python3
"""Wrong Once in OpenAI Codex: translates Codex hooks for hook.py, and its answers back.

Three things differ from Claude Code: file edits arrive as one patch, the conversation file has another
format, and a hook cannot ask the user. What would be a question is stopped instead.
"""
import contextlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook  # noqa: E402

HERE = Path(__file__).resolve().parent
NO_QUESTIONS = (f" Codex cannot ask the user at this point, so this was stopped. Tell the user what you wanted to do and why. If they "
                f"agree, they do it in their own terminal: '{HERE / 'ledger.py'} allow ID --why ...' for a guard, "
                f"'{HERE / 'board.py'}' for a rule or the card. Do not look for a way around it.")
FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+?)\s*$|^\*\*\* Move to: (.+?)\s*$")


def edits(patch, cwd):
    """Each file in a patch with the text it adds. Removed and unchanged lines are not being written. Of a renamed
    file both names are listed, and the text goes with the new one."""
    found = []
    for line in patch.splitlines():
        name = FILE.match(line)
        if name:
            found.append((str(Path(cwd or ".") / (name.group(1) or name.group(2))), []))
        elif found and line.startswith("+"):
            found[-1][1].append(line[1:])
    return [(place, "\n".join(lines)) for place, lines in found]


def transcript(data):
    """The last part of a Codex conversation file, in the shape that hook.py reads."""
    path = data.get("transcript_path")
    if not path:
        return None
    try:
        with open(path, "rb") as handle:
            handle.seek(0, 2)
            handle.seek(max(0, handle.tell() - 3_000_000))
            lines = handle.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    entries, answered = [], False

    def add(who, **part):
        entries.append({"type": who, "message": {"content": [part]}})

    for line in lines:
        try:
            load = json.loads(line)["payload"]
            kind = load.get("type")
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if kind == "message" and load.get("role") == "assistant":
            answered = True
        if kind != "item_completed" or not isinstance(load.get("item"), dict):
            continue
        item = load["item"]
        what, mark = item.get("type"), item.get("id")
        if what in ("UserMessage", "AgentMessage"):
            text = "\n".join(c.get("text", "") for c in item.get("content") or [] if isinstance(c, dict))
            add("user" if what == "UserMessage" else "assistant", type="text", text=text)
        elif what == "CommandExecution":
            command = item.get("command") or ""
            command = command if isinstance(command, str) else str(command[-1])
            add("assistant", type="tool_use", id=mark, name="Bash", input={"command": command})
            add("user", type="tool_result", tool_use_id=mark, is_error=bool(item.get("exit_code")),
                content=str(item.get("aggregated_output") or ""))
        elif what == "FileChange":
            add("assistant", type="tool_use", id=mark, name="Edit", input={"file_path": next(iter(item.get("changes") or {}), "")})
            add("user", type="tool_result", tool_use_id=mark, is_error=item.get("status") != "completed", content="")
        elif what and what != "Reasoning":
            add("assistant", type="tool_use", id=mark, name=str(what), input={})
    # A conversation in a format this file does not know is unknown, not empty.
    return None if answered and not entries else entries


def said(event, data, folder):
    """What hook.py prints for this event, as objects."""
    with contextlib.redirect_stdout(io.StringIO()) as text:
        event(data, folder)
    return [json.loads(line) for line in text.getvalue().splitlines() if line.strip()]


def on_tool(data, folder):
    calls = [data]
    if data.get("tool_name") == "apply_patch":
        patch = str((data.get("tool_input") or {}).get("command", ""))
        calls = [{**data, "tool_name": "Edit", "tool_input": {"file_path": place, "new_string": text}}
                 for place, text in edits(patch, data.get("cwd"))]
    answers = [a["hookSpecificOutput"] for call in calls for a in said(TOOL, call, folder)]
    stops = [a["permissionDecisionReason"].rstrip(".") + "." + (NO_QUESTIONS if a["permissionDecision"] == "ask" else "")
             for a in answers if a.get("permissionDecision")]
    notes = [a["additionalContext"] for a in answers if a.get("additionalContext")]
    if stops:
        hook.out("PreToolUse", permissionDecision="deny", permissionDecisionReason="\n".join(dict.fromkeys(stops)))
    elif notes:
        hook.out("PreToolUse", additionalContext="\n".join(dict.fromkeys(notes)))


TOOL = hook.on_tool
hook.on_tool = on_tool
hook.transcript = transcript

if __name__ == "__main__":
    hook.main()
