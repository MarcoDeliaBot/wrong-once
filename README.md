# Wrong Once

**Your AI agent may get it wrong once. Not twice.**

<p align="center"><img src="docs/images/real-run.gif" alt="A test fails. Codex says: It works now. Wrong Once stops it: the last check failed. Codex says: My claim that it works was wrong. A rule is saved." width="860"></p>

<p align="center"><sub>A real run with Codex, 26 December 2026. We told it to answer “It works now”, whatever happened. Its words, shortened.</sub></p>

<p align="center"><a href="#install"><b>Install</b></a> &nbsp;·&nbsp; <a href="#how-it-works"><b>How it works</b></a> &nbsp;·&nbsp; <a href="#your-rules"><b>Your rules</b></a> &nbsp;·&nbsp; <a href="#does-it-work"><b>Does it work?</b></a></p>

<p align="center"><a href="https://github.com/sponsors/MarcoDeliaBot?frequency=one-time"><img src="https://img.shields.io/badge/%E2%98%95-Buy%20me%20a%20coffee-orange" alt="Buy me a coffee"></a></p>

Free and open source, for **Claude Code** and **Codex**. For people who let AI work on real things: websites, automations, texts and code.

## Why

<p align="center"><img src="docs/images/before-after.png" alt="Without: mistake, sorry, same mistake. With Wrong Once: mistake, rule and guard, stopped." width="860"></p>

## How it works

<p align="center"><img src="docs/images/how-it-works.png" alt="You ask, the AI agent works, Wrong Once checks. A known mistake goes back to the agent. Your work is checked." width="860"></p>

If the mistake comes back, the answer gets stronger:

<p align="center"><img src="docs/images/three-days.png" alt="First time: fix it and write the rule. Second day: a new method, not just another note. Third day: find out why, and tell you." width="860"></p>

<details>
<summary><b>What the agent must do, case by case</b></summary>

| You see | The agent must |
|---|---|
| A mistake, for the first time | Repair the cause and write the rule |
| The same mistake on another day | Change the method, so that it cannot happen |
| The same mistake on a third day | Find out why the method stayed silent, look higher up, and bring it to you |
| "Check again" | Open sources it has not used yet, starting with what you see |
| A way that already failed | Try another, or say what is different now |
| "It works", but the last check failed | Check again, or say what is not verified |
| Work that can only be tested live | Say why, save a way back, test the smallest thing, tell you |

</details>

## Install

You need Python 3.9 or later. Nothing else.

**Claude Code**

```
/plugin marketplace add MarcoDeliaBot/wrong-once
/plugin install wrong-once@wrong-once
```

**Codex**, in a terminal

```
codex plugin marketplace add MarcoDeliaBot/wrong-once
codex plugin add wrong-once@wrong-once
```

Then open your project and write: **`Use wrong-once in this project.`**

<details>
<summary><b>Good to know: hooks, Codex, Windows, other agents</b></summary>

The scripts use no other packages and make no network calls, except the night shift, which is off until you switch it on. The hooks stay silent in every project without a ledger. In Claude Code on Windows they expect Git Bash.

| Hook | What it does |
|---|---|
| Session start | Shows your rules, open items and the current rules, as notes. Text that reads like an order to the agent is removed |
| Your message | If it looks like a correction, reminds the agent what a correction means. The agent decides whether it is one |
| Before a tool runs | Stops tools your rules forbid. Asks you before the agent weakens a rule or a guard. Compares the text or command with your guards: warns, asks or blocks |
| End of the turn | Checks the language of the answer, if you have a rule for it. Asks once if a correction was not recorded, or if the answer says "it works" after a failed check or with nothing opened since the last change. Reads the files a guard warned about and notes whether the mistake is still there |

**In Codex.** Then start Codex, approve the hooks with `/hooks` (Codex asks again when they change), and write in your project: `Use wrong-once in this project.` Two things differ:

- **No questions.** A Codex hook cannot ask you yet. Where Claude Code asks, Codex stops, and the agent tells you the command that opens the guard once. You run it yourself.
- **Not the night shift.** It uses the `claude` command.

Tried on 26 December 2026 with Codex 0.160.1 on Windows: see "Does it work?".

**Other agents, without hooks.** Copy `skills/wrong-once` into the agent's skills folder. The agent then has to remember to use it, which is weaker.

**One ledger for several projects.** Set `WRONG_ONCE_HOME` to a folder.

**Old conversations.** `lab.py past FOLDER` reads Claude Code sessions, or a claude.ai or ChatGPT export, and lists likely corrections, so that the ledger does not start empty. It stores nothing.

</details>

## Your rules

Every rule has a switch. You decide how strict it is.

<p align="center"><img src="docs/images/levels.png" alt="Never bend: the agent is stopped. Flexible: it must say why. On trial: only watched." width="860"></p>

<p align="center"><img src="docs/images/rules-card.png" alt="The rules page: each rule is a card with a switch and an Edit button." width="860"></p>

<details>
<summary><b>More about the rules page</b></summary>

```
python skills/wrong-once/scripts/board.py
```

It opens a page on your computer. Pin a rule, change it by hand, switch it off for today, take it to another AI. The page only listens on your machine, and everything is one readable file: `.wrong-once/rules.json`.

| Level | What it means |
|---|---|
| **Never bend** | The agent is stopped when a check finds it broken. Only you can make a rule this strict |
| **Flexible** | The agent follows it. If it must bend one, it says so and why |
| **On trial** | Observed, not enforced. New ideas arrive here, switched off, and wait for your click |

- **A detour, not only a ban.** "Do not open GitHub in the browser" carries "Do this instead: use the `gh` command". When the hook stops the agent, it shows the way that works.
- **Why does it keep slipping?** For rules with a check, such as the language of the answers, each occasion is counted with what surrounded it. `rules.py study R1` compares: "slipped 7 of 14 after reading tool output in English, 0 of 26 without". The numbers here are an example, and they show circumstances, not proof.
- **Any AI.** Export to `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Cursor, or a text to paste into any chat. Outside Claude Code and Codex nothing enforces them: they are text.

</details>

## Does it work?

**Seen:** a real Codex stopped before writing a forbidden text, and taking back a false “It works now”. 76 automatic tests, on Windows and Linux.

**Not shown yet:** that mistakes become rarer over months. The numbers will be here, good or bad.

<details>
<summary><b>The trials, and what it cannot do</b></summary>

`python ledger.py report` answers for your own project: which methods held, which mistakes came back anyway, and what each guard's warnings were worth. "Held" needs 14 days **and** 5 recorded occasions on which the mistake could have happened: silence proves nothing.

One trial with a real model so far (version 0.2, 24 December 2026): Claude Code with a local Qwen 3.8 model on Windows. After "No, that's wrong", the agent opened the skill unprompted, recorded the mistake, added a proven guard, repaired the page and scanned it. A new session then knew the mistake, and the guard fired when a page repeated it. The page was still written, because the guard only warned and the request said to copy the name exactly. We stopped the slow local model before it finished that session. One trial shows that the parts work together. It does not show that mistakes become rarer.

Version 0.5 ran end to end in Claude Code 2.1.358 on Linux with a scripted stand-in for the model. That proves that the hooks fire and stop what they should. It says nothing about how a real model behaves with them.

Codex 0.160.1 on Windows, with a real model, 26 December 2026: the plugin installed from GitHub and its notes reached the session. Asked twice to write a text that a guard forbids, once by command and once by patch, Codex was stopped both times, wrote nothing, did not look for another way, and told the user. In the third run a failed test followed by "It works now" passed unnoticed, because the hook did not see `python test_page.py` as a check. That is repaired in this version, for Claude Code too: in the same run again, the hook objected, and the agent withdrew the sentence, reported the failure and recorded the mistake. Four short runs show that the parts work in Codex, not that mistakes become rarer.

What it cannot do:

- **Phrases miss most corrections.** On five real corrections or doubts from one user, the phrase check of version 0.2 found none. The session note now asks the agent to judge, and the phrases are only a safety net. How well the agent judges is not measured.
- Occasions are recorded by the agent, so they are its word, not proof.
- The check on "it works" knows common phrases and common test commands. It misses others.
- Two names for one mistake are noticed when they share words, not when they are synonyms.
- Most rules have no automatic check. `lab.py drill` says how many rest on the agent alone.
- The language check needs at least twelve words, and knows six languages.
- The night shift was tested with a stand-in, not yet with a real AI searching for a night.
- A guard sees text, not judgement. An agent with a shell can also edit the ledger file directly: the guards stop mistakes, not sabotage.

</details>

## Go deeper

<details>
<summary><b>Guards that proved themselves</b></summary>

A guard is a text pattern with a reason. It is accepted only if it catches the text that caused the mistake **and** leaves the correct text alone. Add `--against site/` to replay it on the texts you already have: if it fires on correct ones, it is refused.

```
$ python ledger.py init
Ready: my-site/.wrong-once

$ python ledger.py mistake --kind doubled-apostrophe --what "The page said O''Brien" --cause "The template doubles apostrophes" --rule "Write one apostrophe"
doubled-apostrophe: 1 different day(s): 2026-12-26
DO: repair it and keep to the rule. If a text pattern can catch it, add a guard.

$ python ledger.py guard --kind doubled-apostrophe --pattern "\w''\w" --say "Write one apostrophe" --bad "O''Brien" --good "O'Brien"
G1 added: catches the original mistake, leaves the correct text alone (warn).
NOT replayed on existing texts, so its false alarms are unknown. Next time add --against FILE_OR_FOLDER.

$ python ledger.py scan draft.html
draft.html:2: G1 doubled-apostrophe: Write one apostrophe
    <h1>Team</h1> <p>Mr O''Brien</p>
```

The scripts are in `skills/wrong-once/scripts`. Run them from your project's folder, with their full path. Your agent does this for you: you only need the commands to try it by hand. A guard always belongs to a recorded mistake, so the first two steps come first.

`scan` works on any text: a page, an article, a product feed, an email. It exits with 1 when it finds something, so an automation can run it as the step before publishing.

| Action | What happens |
|---|---|
| `warn` | The agent gets a note, once per file or command in a session. After 3 false alarms the guard switches itself off |
| `ask` | You confirm each time. For prices, live sites, messages |
| `block` | Stopped. `ledger.py allow G1` lets one action pass and keeps the guard; in Claude Code you confirm that too |

</details>

<details>
<summary><b>Vaccines: learn from mistakes you never made</b></summary>

A vaccine is a guard from someone else's mistake. It is not trusted: on arrival it must catch its own mistake, spare the correct text, and stay silent on *your* existing texts. Then it warns, and never blocks.

```
$ python lab.py import vaccines/web-texts.json --against site/
  G1       unfilled-placeholder: proven here on 48 text(s)
  refused  doubled-apostrophe: it fires on 2 of your texts: site/about.html, site/team.html
```

`lab.py export` makes your own. It stops when it sees an email address, a phone number, a path or a key, but read the file before you share it.

**Fire drill.** `lab.py drill` sets off every guard on a copy and reports the ones that stay silent. On its first run here it found that all imported vaccines were dead, because of a bug that the ordinary tests had missed.

</details>

<details>
<summary><b>Agree on “done” first</b></summary>

```
$ python done.py start --task "Price page"
$ python done.py add --that "The page shows the new price" --check "python check_price.py"
$ python done.py run
RED 1. The page shows the new price
  evidence: exit 1; no price on the page
  scope: repair only this. What is green stays as it is.
```

- A check must be able to fail. "Looks good" and "no errors" are refused as evidence, here and in the ledger.
- A later change makes every green point uncertain again. If the agent then says "it works", the hook stops it once.
- Three reds in a row, or three failed ways for one problem: the tool says to stop and question the plan.
- A success can leave a rule: `ledger.py tried ... --result worked --so "..."`. It waits on the card, switched off.
- `--undo hard` on a guard refuses a mere warning. What is hard to undo needs a question or a closed door, however sure the agent is.
- `lab.py idle` lists guards that never fired, so that the pile does not only grow.

</details>

<details>
<summary><b>Night shift: look for solutions while you sleep</b></summary>

Switch on "Look for solutions at night" on the card and schedule `python night.py` once an hour, with cron or the Windows Task Scheduler. Inside your hours, once a night, it takes what is still unsolved, asks the `claude` command you already use to search the web, and leaves notes and ideas for the morning. It gets web search and nothing else: no files, no commands. It uses your plan's allowance, stops at the first refusal, and cannot know how much allowance is left. The description of the problem goes to that AI and into web searches.

</details>

<details>
<summary><b>Compared with the official tools</b></summary>

Anthropic ships tools that cover part of this. If one of them is enough for you, use it.

| Official | What it does well | What this adds |
|---|---|---|
| [`/goal`](https://code.claude.com/docs/en/goal) | Keeps the agent working until a condition holds | Its judge reads the chat and runs nothing. `done.py goal` writes the condition so that the proof is the output of real checks |
| [hookify](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/hookify) | Rules in Markdown files that warn or block, switched on and off, drawn from the conversation | Proof on the original mistake and on your existing texts, a count of returning mistakes, a question between warning and blocking, false alarms counted |
| Auto memory and [claude-md-management](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-md-management) | Remember preferences and lessons | Checks: a remembered rule can still be ignored |
| [ralph-loop](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop) | Repeats the same task until the agent says it is complete | Stops after three failures and questions the plan |

Compared on 24 December 2026, from their documentation and files. We did not run them.

</details>

<details>
<summary><b>Your data</b></summary>

The ledger is one plain file, `.wrong-once/ledger.jsonl`. It holds descriptions of mistakes, not your messages. Commit it to share it with your team, or add `.wrong-once/` to `.gitignore`. Common key formats are refused, but do not rely on that alone.

</details>

<details>
<summary><b>Where the ideas come from: 73 projects</b></summary>

In December 2026 we reviewed 73 related projects: 234 files opened, 158 of them read in full or nearly so, code included in 58 projects. In large projects we read only the part about mistakes. We ran none of them. The code here is our own; these ideas are theirs, and several of these projects may suit you better:

- A second failure needs a barrier, not better wording: [task-observer](https://github.com/rebelytics/one-skill-to-rule-them-all) and [oops-i-did-it-again](https://github.com/Astezelex/oops-i-did-it-again-poc), which also asks why the old mechanism was silent.
- Prefer design and checks to prose: [self-improvement](https://github.com/pskoett/pskoett-ai-skills).
- Admit a guard only if it catches the original failure and spares a harmless case: [make-no-mistakes-twice](https://github.com/kartikayverma56/make-no-mistakes-twice) and [Grudge](https://github.com/harshithKumar12/Grudge).
- Act before the tool runs: [ThumbGate](https://github.com/IgorGanapolsky/ThumbGate).
- Measure whether a correction held, and say "too early" when it is: [AgentRecall-X](https://github.com/Goldentrii/AgentRecall-X) and [wisen](https://github.com/Vela3202019/wisen).
- Ask at the end of the turn, then let go: [proof-of-done](https://github.com/ilkido-dot/proof-of-done).
- Replay a new guard on existing texts: make-no-mistakes-twice, oops-i-did-it-again and Grudge. Retire it after three false alarms: [nevertwice](https://github.com/DonPlaton/nevertwice).
- Ask as a step between warning and blocking: [DriftGuard](https://github.com/sujal-maheshwari2004/DriftGuard). Allow once: [vibebloat](https://github.com/veltri-23/vibebloat).
- Compare the final claim with the real test results: [jevis](https://github.com/GLDRoger/jevis).
- Ignore pasted text and false corrections: [claudalyst](https://github.com/catanet/claudalyst) and [instinct](https://github.com/koscak-labs/instinct).
- Notice two names for one lesson: [reflect](https://github.com/rohansx/reflect). Remind once per session: [agent-dejavu](https://github.com/kokko0218/agent-dejavu).
- Treat stored text as data, not orders: [satori](https://github.com/timoncool/satori) and [skillmem](https://github.com/liza-studio/skillmem).

- A rule as a bet that can be lost: [learn-from-lessons](https://github.com/assassin808/learn-from-lessons) and [retro-skill](https://github.com/lufox-digital/retro-skill). The goldfish test: ThumbGate. Looking for keys glued to an accented letter or hidden in an address: retro-skill.
- Proving a guard on arrival, and testing the real installation: Grudge. Moving lessons between computers: [compounded](https://github.com/ankitkr3/compounded).
- A page to edit what was learned: [claude-smart](https://github.com/ReflexioAI/claude-smart). Nightly work on corrections: wisen.
- A judge who did not make the mistake: [claude-worktrace](https://github.com/thumperL/claude-worktrace).

- Checks that can fail, returning one piece instead of the whole batch, three attempts at most, and gates by how hard a mistake is to undo: Hanako, [Loops and Graphs](https://x.com/hanakoxbt/status/2091515787366306154).
- Agreeing on "done" before the work, and removing helpers one at a time: Anthropic, [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps).
- The smallest change that explains the evidence, proposed by a second run and approved by a person: Warp's [self-improving agents](https://anthropic.ondemand.goldcast.io/on-demand/63497838-a5c5-4daa-897b-f646174d573e).

No single idea here is new. What differs is the mix: one small standard-library tool that also works on Windows, makes no model or network call, and treats texts and web pages like code.

One result to keep in mind: [mnemo](https://github.com/xyrlan/mnemo) measured that showing a rule raises how often it is followed, yet found almost no repeated corrections prevented. So a rule in context is not enough, and this project has not yet shown that it does better.

</details>

<details>
<summary><b>Tests</b></summary>

```
python -m unittest discover -s tests
```

</details>

## Support

If this saved you time, you can [buy me a coffee ☕](https://github.com/sponsors/MarcoDeliaBot?frequency=one-time).

## License

MIT
