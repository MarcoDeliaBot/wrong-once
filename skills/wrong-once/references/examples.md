# Worked cases

Real situations, with names and details removed.

| Mistake | Kind (the cause) | What fixed it |
|---|---|---|
| Said an overnight job had published nothing. The user saw three new posts: they had come out the evening before | `reported-without-looking` | Open the site and the user's email before the logs; always give the time |
| Evening tests used up the nightly limit, because the limit looked at the last hours | `wrong-time-window` | Count from midnight, using the date written in the record |
| An old item looked new, because its "updated" date changed with every correction | `wrong-time-window` | Use the creation date |
| The job sent no email when there was nothing to report, so silence looked like a fault | `silent-when-empty` | Always send, with the reason |
| A new filter missed the very sentence it was written for | `rule-not-tested-on-real-case` | Test every rule on the input that caused it |
| "Check again" was answered by reading the same log again | `same-check-repeated` | Open two new sources first |
| A leaked-password warning was treated as a list to shorten | `signal-treated-as-goal` | Start from the harm: where can that password spend money or read mail? |
| Two steps in one sentence; the user took the clean-up step for the solution | `unclear-instruction` | One step at a time, with its purpose |
| The browser was blocked, so the user got the steps to send a complaint, three times. An address of the right office was in an old email all along | `work-handed-back` | Name the result, then look for three other allowed ways before handing anything back |
| A configuration file was printed whole, keys included | `secret-printed` | Filter values before printing |
| The time in a message was estimated and wrong | `wrong-time-window` | Read the clock |

The last row is the same kind as the second, on another day. That is the point of the count: the method had to change, from "be careful with times" to "take the time from a clock".

## A guard from a real case

An automation published names with two apostrophes. The rule "check the names" did not hold. The method that did: a guard on the generated text, run as the step before publishing.

    ledger guard --kind doubled-apostrophe --pattern "\w''\w" --say "Write one apostrophe" --bad "O''Brien" --good "O'Brien"
    ledger scan draft.html || stop the publishing step
