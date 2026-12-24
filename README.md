# Twice Shy

**Your AI agent wrote the lesson down. Then it made the same mistake again.**

Twice Shy is a skill for AI agents that treats a returning mistake as proof that the rule failed. It counts on how many different days each kind of mistake came back, and it asks for a new method instead of a louder note.

> Status: early. The script is tested. How well agents follow the skill is still being measured, and this page will carry the numbers.

## What it does

| Different days | The agent must |
|---|---|
| **1** | Repair the cause and write the rule |
| **2** | Change the method, so that the mistake cannot happen |
| **3+** | Look for the cause higher up and bring it to you |

It also makes the agent:
- open what **you** see before it says "done" or "it failed";
- open new sources when you say "check again", not the same log twice;
- remember the ways it tried, and refuse one that already failed;
- treat a test on a live system as a choice, with a reason and a way back.

The count is kept by a small Python script, not by the agent's memory. `ledger.py check` returns an error while a returned mistake has no new method, so you can use it in a hook or in CI.

## Install

Copy `skills/twice-shy` into your agent's skills folder. For Claude Code that is `~/.claude/skills/`; for Codex, `~/.codex/skills/`. You need Python 3.9 or later. There is nothing else to install, and the script makes no network calls.

Then tell your agent: `Use twice-shy in this project.` It creates `.twice-shy/` with a short profile to fill in and an empty ledger.

The ledger holds descriptions of your work. Decide whether to commit it or to add `.twice-shy/` to `.gitignore`. Common key formats are refused, but do not rely on that alone.

## Try the script

    python skills/twice-shy/scripts/ledger.py init
    python skills/twice-shy/scripts/ledger.py mistake --kind wrong-time --what "Estimated the time" --rule "Be careful"
    python skills/twice-shy/scripts/ledger.py report

## How it differs

Other skills already log lessons, and some count repeats. [self-improvement](https://github.com/pskoett/pskoett-ai-skills) promotes recurring patterns into the agent's instructions, and [task-observer](https://github.com/rebelytics/one-skill-to-rule-them-all) improves your whole skill library. Twice Shy is narrower: one ledger, one count, and a required change of method when a rule did not hold.

## Tests

    python -m unittest discover -s tests

## License

MIT
