---
name: wrong-once
description: Use before reporting that something worked, failed or stopped, whenever a defect is found, and whenever a way is blocked and you are about to hand the work back, and whenever the user corrects you or says "check again" or "are you sure". Verifies against what the user sees, repairs the cause, counts on how many different days each kind of mistake came back, changes the method when a rule did not hold, and scans texts, pages and commands for mistakes already made.
license: MIT
---

# Wrong Once

A mistake is normal. Denying it, freezing in front of it, or trying the same thing again is not.
Writing a rule down does not prove the rule works. If the mistake comes back, the rule failed: change the method, not the wording.

`scripts/ledger.py` keeps the count, because an agent that counts its own mistakes from memory gets it wrong. It needs Python 3.9+ and nothing else. Below, `ledger` means `python <this skill's folder>/scripts/ledger.py`. Run `ledger init` in the project's root folder; after that it finds `.wrong-once/` from any subfolder. To share one ledger between projects, set `WRONG_ONCE_HOME` to a folder.

## 0. Start
1. If `.wrong-once/` does not exist, run `ledger init`. If `.wrong-once/profile.md` still has blanks, fill in what you know and ask the user only for what blocks the work.
2. Read `.wrong-once/profile.md`: what the user looks at, what always needs a yes, and how they like to be answered.
3. Read the user's rules: `rules list` (`rules` means `python <this skill's folder>/scripts/rules.py`). They come before your habits. See section 8.
4. Run `ledger check`. An open item means that a mistake came back and nobody has changed the method yet.

If the user asked only for an analysis or an answer, give that and change nothing.

## 1. Find the harm behind the signal
An alert, an error or a request is a signal. The work is the problem behind it.
1. Write the real harm in one line: what can go wrong for the user (money, customers, data, access)?
2. Find at least three different ways to deal with it.
3. Choose the one that removes the harm, not the one that silences the signal.

## 2. Before you report a result
Look in this order. The first source outranks the others.
1. The real result, opened the way a visitor or customer would open it.
2. What the user received or is looking at (email, screen, notification).
3. The plan or status record.
4. Logs and run history. They explain why; they do not prove that something came out.

If two sources disagree, find the reason before you write. Then write what happened first, with its date and time. Take the time from a clock, never from an estimate.

## 3. When you find a defect
"Harmless", "it will fix itself" and "it won't happen tonight" do not close a defect.
1. `ledger look <words>`: which ways were already tried here?
2. Cause: name in one line the rule or step that is wrong.
3. Repair only that. Do not change the goal of the thing you repair.
4. Test the case that failed and a normal case, in the place chosen in section 6.
5. Look for the same cause elsewhere. If someone else owns that work, tell them; do not edit it.
6. Record it (section 5).

Ask first when the repair costs money, changes prices, deletes data, contacts people, belongs to someone else, or is listed under "Always ask" in the profile.

## 4. When the user says "check again"
The same check gives the same answer, so change the check.
A correction needs no special words. "Were there only ten?", "I count three" and the same request sent twice are corrections too. You judge this; the hook only knows common phrases.
1. Assume the user is right: what are they looking at that you have not opened?
2. List the sources you already used. They are no longer enough.
3. Open at least two new ones, starting with what the user sees.
4. Look for evidence that proves you wrong.
5. Question the words too: do "today", "new" and "published" mean the same to both of you?
6. Answer with what the user sees, then explain the difference.

After two attempts with the same result, the method is wrong. Do not make a third identical attempt.

### When a way is blocked
An order is done when the result exists, not when you have explained how the user could get it. One closed door is not a closed job.
1. Name the result the user asked for, without the tool: "the complaint reaches the courier", not "the form is filled in".
2. Try the blocked way again only if something changed.
3. Before you hand anything back, look for at least three other ways to the same result with what you already have: another channel (email, connector, API, command), an earlier contact or conversation, another person or office that can do it.
4. Take the first way that stays within the yes you already have. Tell the user which way you used, and what differs from the one they expected.
5. Never go around a refusal, a permission or a security check. Another way means another allowed channel, not a trick.
6. Hand back only the step that nobody else can do, once, in one line, with the ways you tried. Do not send the same instructions twice.

"You do it" after you gave instructions is a correction: record it as `work-handed-back`.

## 5. Record it
**First, the mistake.** Methods and guards belong to a recorded mistake. Name the kind by its cause, not by where it happened. Reuse an existing kind when the cause is the same.

    ledger mistake --kind reported-without-looking --what "Said nothing was published; three posts were live" --cause "Read the log, not the site" --rule "Open the site first"

`--cause` says why it happened, not what happened. If a new kind looks like one you already have, the script stops and shows it: same cause, same name; different cause, repeat with `--not-same-as`. If you find two names for one mistake later, join them: `ledger merge --kind a --into b --why "..."`.

The script counts different days, not occurrences, and answers with what to do:

| Different days | What it means | What you do |
|---|---|---|
| 1 | New mistake | Repair it and write the rule |
| 2 | The rule did not hold | Change the method so that the mistake cannot happen: an automatic check, a script that stops, a fixed template, a different source |
| 3 or more | The new method failed too | Look for the cause higher up (tool, structure, way of working) and take it to the user with your advice and the reason |

From the second day on, the item stays open until you record the new method:

    ledger method --kind reported-without-looking --by check --change "Report step fails unless a page URL and time are attached" --expect "No report without a page address in the next weeks."

`--expect` is your bet: what will be different if you are right. When the mistake comes back, the script shows you the lost bet.

Prefer, in this order: `design` (the wrong choice no longer exists), `check` or `script` (it stops by itself), `template`, `source`, `process`. If a method already existed, find out why it stayed silent and say so with `--old-method`: `too-narrow` (it missed this shape), `not-run` (nothing called it) or `wrong-cause`.

**A guard, when a text pattern can catch the mistake.** It works on page texts, articles, messages, settings and commands:

    ledger guard --kind doubled-apostrophe --pattern "\w''\w" --say "Write one apostrophe" --bad "O''Brien" --good "O'Brien"
    ledger scan article.html

A guard is accepted only if it catches the text that caused the mistake and leaves the correct text alone. Use the real text for `--bad` (`@file` reads it from a file). Then replay it on texts that already exist, such as the published pages: `--against site/`. If it fires there, the script shows where: narrow the pattern, or announce the real mistakes with `--real-hits N`.

It warns by default, once per file or command in a session. `--action ask` makes the user confirm each time: use it for prices, live sites and messages. `--action block` is for something that is never right and needs the user's yes. Both need `--against`. If the user wants a blocked action once, `ledger allow G1 --why "..."` lets one pass and keeps the guard; never run it without their yes.

After a warning, the hook reads the file at the end of the turn and notes whether the mistake was fixed or kept. If the text was right, say so: `ledger outcome G1 --result false-alarm --why "..."`. After 3 false alarms a warning switches itself off; for ask and block guards, take it to the user. Add `--retire-when "..."` to a guard or method that depends on something that may change. In an automation, run `ledger scan` as the step before publishing: it exits with 1 and names the line and the guard. Switch off a guard that disturbs real work with `ledger retire`.

**The ways you tried**, failed ones included:

    ledger tried --problem "report is wrong" --way "reread the same log" --result failed --why "log does not show published pages" --where read-only

Record the way that worked too: when the same problem returns, the script shows it. It refuses a way that already failed for the same problem, unless you say what is different now with `--changed`.

A rule must pass the goldfish test: someone who never saw this chat must know what to do. "As I said" and "be more careful" are refused.

Never record passwords, keys, tokens or personal data. The script stops common key formats, but it cannot recognise everything.

**When it goes well.** After a method exists, record each time the same situation came up and the mistake did not happen, with what you looked at: `ledger went-well --kind reported-without-looking --seen "opened the blog, two posts, 07:10"`. Silence is not success: a method that was never put to the test has proved nothing.

**Whether it helped.** `ledger report` says that a method held only after 14 days and 5 occasions. It also shows which mistakes came back anyway, where there is not enough to say, and what each guard's warnings were worth. Use those words with the user; do not claim more.

If a hook note says that a message may be a correction and it was not one, close it with `ledger dismiss --why "..."`.

## 6. Where to test: a choice, not an accident
Prefer a copy: a duplicate, staging, a draft, fake data, sending switched off.
Sometimes a copy does not exist or does not show the defect. Then testing on the live system is allowed, as a deliberate choice:
1. Say why a copy is not enough.
2. Save the current state and write how to go back.
3. Test the smallest thing possible, at a quiet time if the work can wait.
4. Check at once as a visitor. If something broke, go back first and investigate later.
5. Tell the user that you tested live, why, and what happened.

    ledger tried ... --where live --reason "staging has no payment step" --undo "restore backup 14:05"

If you cannot go back, or the test touches prices, money, customers or data to be deleted, the choice belongs to the user.

## 7. Before you send the answer
- Did I open the real result, after my last change?
- What is not verified? Say it in the answer.
- If the user corrected me: which new source did I open? If none, I have not checked.
- Is there a defect I found and did not repair or report?
- Does `ledger check` pass?
- Did I record the ways that failed?

## 8. The user's card
`.wrong-once/rules.json` is the user's. They change it by hand, or with switches in `python <this skill's folder>/scripts/board.py`, which opens a page on this computer.

| Level | What you do |
|---|---|
| hard | Never bend it. If it blocks the work, stop and ask |
| flexible | Follow it. If you must bend it, say so and why |
| trial | Follow it. It is being observed |

When the user gives a standing instruction, propose it: `rules add --text "..." --instead "the way that works" --why "..."`. Say in one line that it is on the card. Add `--language it` when it is about the language of your answers, or `--tool "pattern"` when it forbids a tool: then a hook checks it. Only the user makes a rule hard, switches one off or approves one.

When a rule keeps slipping, do not write it again in capitals. Run `rules study R1`: it compares the turns with and without each circumstance. Change that circumstance.

Rules for other assistants: `rules export --to agents --write AGENTS.md` (also `claude`, `gemini`, `cursor`), or `--to chat` for a text to paste anywhere.

## 9. Agree on "done" before you begin
For work with more than a couple of steps, write first what must be true at the end, as checks that can fail (`done` means `python <this skill's folder>/scripts/done.py`):

    done start --task "Price page"
    done add --that "The page shows the new price" --check "python check_price.py"
    done add --that "The photo is the ordered model" --look "https://example.com/product"

- "It looks good", "no errors" and "I am sure" are not checks. No error only means that nobody looked.
- `done run` runs the commands. For a thing to look at: `done seen 2 --saw "red bicycle, model 40"`.
- Repair only what is red. What is green stays as it is: rewriting it makes it uncertain again.
- After a change, everything counts as not checked. Run it again before you say that it works.
- Red three times, or three ways that failed: stop. The fault is in the plan or in the cause you believe. Go back there, or ask.
- In Claude Code, `done goal` prints the same agreement as a `/goal` line. The user pastes it, and the agent keeps working until the checks are green or the turns are used up.
- `done close` works only when all is green. Otherwise `--give-up "why"`, and tell the user what is missing.

When something worked, keep what it taught: `ledger tried ... --result worked --so "Empty the cache before every release"`. It waits on the card for the user's yes.

How much freedom depends on how hard a mistake is to undo, never on how sure you feel. For deleting, paying, publishing or sending, add the guard with `--undo hard`: it must ask or block.

## 10. The lab
`lab` means `python <this skill's folder>/scripts/lab.py`.
- `lab drill`: a fire drill on a copy. Every guard must ring for its own mistake and stay silent for the correct text. Run it after each change to a guard.
- `lab import FILE --against FOLDER`: vaccines, guards from other people's mistakes. Each one is proven again on these texts. Start with `vaccines/web-texts.json` in the repository.
- `lab export`: your guards for others. It holds real sentences: show the user what leaves.
- `lab past PATH`: likely corrections in saved conversations. Ask before you read them.
- `lab idle`: guards that never fired. After the drill, switch off one at a time.
- `lab judge KIND`: a page for an agent that did not do the work. Use it when a mistake reaches the third day.
- `night.py`: when the switch on the card is on, it searches the web for what is still unsolved. Its ideas wait on the card, switched off. In the morning, show them to the user.

More: `references/examples.md` has worked cases.
