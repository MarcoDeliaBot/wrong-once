---
name: wrong-once
description: Use before reporting that something worked, failed or stopped, whenever a defect is found, and whenever the user corrects you or says "check again" or "are you sure". Verifies against what the user sees, repairs the cause, counts on how many different days each kind of mistake came back, changes the method when a rule did not hold, and scans texts, pages and commands for mistakes already made.
license: MIT
---

# Wrong Once

A mistake is normal. Denying it, freezing in front of it, or trying the same thing again is not.
Writing a rule down does not prove the rule works. If the mistake comes back, the rule failed: change the method, not the wording.

`scripts/ledger.py` keeps the count, because an agent that counts its own mistakes from memory gets it wrong. It needs Python 3.9+ and nothing else. Below, `ledger` means `python <this skill's folder>/scripts/ledger.py`. Run `ledger init` in the project's root folder; after that it finds `.wrong-once/` from any subfolder. To share one ledger between projects, set `WRONG_ONCE_HOME` to a folder.

## 0. Start
1. If `.wrong-once/` does not exist, run `ledger init`. If `.wrong-once/profile.md` still has blanks, fill in what you know and ask the user only for what blocks the work.
2. Read `.wrong-once/profile.md`: what the user looks at, what always needs a yes, and how they like to be answered.
3. Run `ledger check`. An open item means that a mistake came back and nobody has changed the method yet.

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
1. Assume the user is right: what are they looking at that you have not opened?
2. List the sources you already used. They are no longer enough.
3. Open at least two new ones, starting with what the user sees.
4. Look for evidence that proves you wrong.
5. Question the words too: do "today", "new" and "published" mean the same to both of you?
6. Answer with what the user sees, then explain the difference.

After two attempts with the same result, the method is wrong. Do not make a third identical attempt.

## 5. Record it
**First, the mistake.** Methods and guards belong to a recorded mistake. Name the kind by its cause, not by where it happened. Reuse an existing kind when the cause is the same.

    ledger mistake --kind reported-without-looking --what "Said nothing was published; three posts were live" --rule "Open the site first"

The script counts different days, not occurrences, and answers with what to do:

| Different days | What it means | What you do |
|---|---|---|
| 1 | New mistake | Repair it and write the rule |
| 2 | The rule did not hold | Change the method so that the mistake cannot happen: an automatic check, a script that stops, a fixed template, a different source |
| 3 or more | The new method failed too | Look for the cause higher up (tool, structure, way of working) and take it to the user with your advice and the reason |

From the second day on, the item stays open until you record the new method:

    ledger method --kind reported-without-looking --by check --change "Report step fails unless a page URL and time are attached"

Prefer, in this order: `design` (the wrong choice no longer exists), `check` or `script` (it stops by itself), `template`, `source`, `process`. If a method already existed, find out why it stayed silent and say so with `--old-method`: `too-narrow` (it missed this shape), `not-run` (nothing called it) or `wrong-cause`.

**A guard, when a text pattern can catch the mistake.** It works on page texts, articles, messages, settings and commands:

    ledger guard --kind doubled-apostrophe --pattern "\w''\w" --say "Write one apostrophe" --bad "O''Brien" --good "O'Brien"
    ledger scan article.html

A guard is accepted only if it catches the text that caused the mistake and leaves the correct text alone. Use the real text for `--bad` (`@file` reads it from a file). It warns by default. Use `--action block` only with the user's yes, and only for something that is never right. In an automation, run `ledger scan` as the step before publishing: it exits with 1 and names the line and the guard. Switch off a guard that disturbs real work with `ledger retire`.

**The ways you tried**, failed ones included:

    ledger tried --problem "report is wrong" --way "reread the same log" --result failed --why "log does not show published pages" --where read-only

The script refuses a way that already failed for the same problem, unless you say what is different now with `--changed`.

Never record passwords, keys, tokens or personal data. The script stops common key formats, but it cannot recognise everything.

**Whether it helped.** `ledger report` shows which methods held for 14 days or more, which mistakes came back anyway, and where it is too early to say. Use those words with the user; do not claim more.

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
- Did I open the real result?
- If the user corrected me: which new source did I open? If none, I have not checked.
- Is there a defect I found and did not repair or report?
- Does `ledger check` pass?
- Did I record the ways that failed?

More: `references/examples.md` has worked cases.
