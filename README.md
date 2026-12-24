# Wrong Once

**Your AI agent may get it wrong once. Not twice.**

Wrong Once is a free skill and Claude Code plugin for people who let AI agents work on real things: websites, automations, content and code. It treats a mistake that comes back as proof that the rule failed, and asks for a different method instead of a louder note.

> **Status: private preview.** The scripts are tested. The effect on real work is still being measured, and this page will carry the numbers, good or bad.

## What happens

| You see | The agent must |
|---|---|
| A mistake, for the first time | Repair the cause and write the rule |
| The same mistake on another day | Change the method, so that it cannot happen |
| The same mistake on a third day | Find out why the method stayed silent, look higher up, and bring it to you |
| "Check again" | Open sources it has not used yet, starting with what you see |
| A way that already failed | Try another, or say what is different now |
| "It works", but the last check failed | Check again, or say what is not verified |
| Work that can only be tested live | Say why, save a way back, test the smallest thing, tell you |

## Guards that proved themselves

A guard is a text pattern with a reason. It is accepted only if it catches the text that caused the mistake **and** leaves the correct text alone. Add `--against site/` to replay it on the texts you already have: if it fires on correct ones, it is refused.

```
$ python ledger.py guard --kind doubled-apostrophe --pattern "\w''\w" --say "Write one apostrophe" --bad "O''Brien" --good "O'Brien"
G1 added: catches the original mistake, leaves the correct text alone (warn).
NOT replayed on existing texts, so its false alarms are unknown. Next time add --against FILE_OR_FOLDER.

$ python ledger.py scan draft.html
draft.html:12: G1 doubled-apostrophe: Write one apostrophe
```

`scan` works on any text: a page, an article, a product feed, an email. It exits with 1 when it finds something, so an automation can run it as the step before publishing.

| Action | What happens |
|---|---|
| `warn` | The agent gets a note, once per file or command in a session. After 3 false alarms the guard switches itself off |
| `ask` | You confirm each time. For prices, live sites, messages |
| `block` | Stopped. `ledger.py allow G1` lets one action pass and keeps the guard; in Claude Code you confirm that too |

## Install

You need Python 3.9 or later. The scripts use no other packages and make no network calls.

**Claude Code, with hooks.** Inside Claude Code:

```
/plugin marketplace add MarcoDeliaBot/wrong-once
/plugin install wrong-once@wrong-once
```

Then, in your project: `Use wrong-once in this project.` The hooks stay silent in every project without a ledger. On Windows they expect Git Bash.

| Hook | What it does |
|---|---|
| Session start | Shows open items and the current rules, as notes. Text that reads like an order to the agent is removed |
| Your message | If it looks like a correction, reminds the agent what a correction means. The agent decides whether it is one |
| Before a tool runs | Compares the text or command with your guards: warns, asks or blocks |
| End of the turn | Asks once if a correction was not recorded, or if the answer says "it works" after a failed check or with nothing opened since the last change. Reads the files a guard warned about and notes whether the mistake is still there |

**Other agents, without hooks.** Copy `skills/wrong-once` into the agent's skills folder, for Codex `~/.codex/skills/`. The agent then has to remember to use it, which is weaker.

**One ledger for several projects.** Set `WRONG_ONCE_HOME` to a folder.

## Your data

The ledger is one plain file, `.wrong-once/ledger.jsonl`. It holds descriptions of mistakes, not your messages. Commit it to share it with your team, or add `.wrong-once/` to `.gitignore`. Common key formats are refused, but do not rely on that alone.

## Does it work?

`python ledger.py report` answers for your own project: which methods held, which mistakes came back anyway, and what each guard's warnings were worth. "Held" needs 14 days **and** 5 recorded occasions on which the mistake could have happened: silence proves nothing.

One trial with a real model so far (version 0.2, 24 December 2026): Claude Code with a local Qwen 3.8 model on Windows. After "No, that's wrong", the agent opened the skill unprompted, recorded the mistake, added a proven guard, repaired the page and scanned it. A new session then knew the mistake, and the guard fired when a page repeated it. The page was still written, because the guard only warned and the request said to copy the name exactly. We stopped the slow local model before it finished that session. One trial shows that the parts work together. It does not show that mistakes become rarer.

Version 0.3 ran end to end in Claude Code 2.1.358 on Linux with a scripted stand-in for the model. That proves that the hooks fire and stop what they should. It says nothing about how a real model behaves with them.

What it cannot do:

- **Phrases miss most corrections.** On five real corrections or doubts from one user, the phrase check of version 0.2 found none. The session note now asks the agent to judge, and the phrases are only a safety net. How well the agent judges is not measured.
- Occasions are recorded by the agent, so they are its word, not proof.
- The check on "it works" knows common phrases and common test commands. It misses others.
- Two names for one mistake are noticed when they share words, not when they are synonyms.
- A guard sees text, not judgement. An agent with a shell can also edit the ledger file directly: the guards stop mistakes, not sabotage.

## Where the ideas come from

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

No single idea here is new. What differs is the mix: one small standard-library tool that also works on Windows, makes no model or network call, and treats texts and web pages like code.

One result to keep in mind: [mnemo](https://github.com/xyrlan/mnemo) measured that showing a rule raises how often it is followed, yet found almost no repeated corrections prevented. So a rule in context is not enough, and this project has not yet shown that it does better.

## Tests

```
python -m unittest discover -s tests
```

## License

MIT
