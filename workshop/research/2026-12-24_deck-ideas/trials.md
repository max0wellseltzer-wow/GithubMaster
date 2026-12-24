# switchboard.trial

What can ordinary sessions show? From the 9 priced sessions in `workshop/bench/sessions.csv`:

| compared | spread (sd of the log) | sessions a side to see a 20% difference |
|---|---|---|
| dollars a session | 1.62 | about 1,240 |
| dollars a prompt | 1.14 | about 614 |
| dollars a model call | 0.34 | about 55 |

So a trial compares dollars a model call, and 55 a side is its default. Nine sessions are few; `read` works the spread out again
from the trial's own sessions.

Error rates, 1,000 made-up trials each at that spread (permutation test, 1,000 deals):

| true effect | sessions a side | trials that named a difference |
|---|---|---|
| none | 55 | 4.8% and 4.6% (two seeds) |
| none | 15 | 4.6% |
| 10% | 55 | 30% |
| 20% | 55 | 81% |
| 50% | 15 | 87% |

A false call comes up about as often as the 5% it allows. A 10% effect is mostly missed at 55 a side, and `read` says so.
No trial has been started: which slots to try is Max's choice. Good first ones are sets that change every call's size, such as the
trims together (`ghm context trial start trim_ansi trim_paths trim_pointer trim_shell`).
