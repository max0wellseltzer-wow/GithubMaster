# Checks the thinker uses on its own results
Each runs `--selftest`. Three Claudes who did not write them tried in turn to break what each docstring promises; every flaw they showed by running was mended and is now a selftest line.
- `luck.py`: before a winner counts, what would the best of so many have scored with no difference at all. Says CANNOT TELL when there are too few scores to tell, or the result sits on the 5% line. `runs` counts exactly where few runs are needed.
- `sealed.py`: say the range before looking, in a log where a changed or dropped line shows; then keep score of how sure you were. Sealed predictions that could change the verdict make it CANNOT TELL. A stop mid-write is mended, not called tampering. Two at once wait for each other.
- `judge.py`: builds an exam a judge can fail (fakes that differ in the words, not in length, and not only by small words) and tallies votes: a verdict needs more than half of all judges, the dead counted.

- `left.py`: how many flaws are still unseen, from blind hunts that each looked a different way; refuses with fewer than 4 different looks.

- `notes.py`: say what is about to happen and get the two or three notes of your own that fit it.
- `share.py`: N checks over piles of different size: a pile four times as big gets twice the checks.
- `totals.py`: how many of all findings hold, with a range, from 40 or more judged by lot.
- `pool.py`: several tests added up. Bonferroni and Simes hold when the tests share something; Fisher and Stouffer gave 21 and 30 false alarms in 100 where 5 were promised.
- `worlds.py`: breeds worlds without any effect until a statistic cries discovery, and says whether it may be used.
- `nonsense.py`: feeds an analysis nonsense: could the result have come out any other way?

## Who calls them
| Called by | When | Which |
|---|---|---|
| `remainder.py next` | every round's card | notes |
| `remainder.py exam --checks N` / `--lot N` | more findings than a judge can take | share / totals |
| `remainder.py report` | after a lot; with `--keep` | totals; notes |
| `hive.py score` | under every table | luck, pool, and how many voices the strangers are |
| `hive.py keep` | before an idea that rests on a number is kept | worlds, nonsense, luck, pool |
| by hand | before a long hunt, for a judge of your own, after blind hunts | sealed, judge, left |

Exit codes: 0 fine, 1 the bad outcome the docstring names, 2 CANNOT TELL (including input it cannot read).

## Still known, all small
- luck.py: above 150 runs a side `runs` uses the usual formula, which falls a little short for rare rates (0.01 against 0.05: 282 a side where about 302 are needed).
- sealed.py: the prints are plain hashes kept beside the log, so whoever can edit both can rewrite history; deleting both files, or cutting to the first line and deleting the print, looks like a new or interrupted log. Publish the newest print (`print`) when proof matters.
