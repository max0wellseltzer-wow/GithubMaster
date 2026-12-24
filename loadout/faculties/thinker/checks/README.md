# Checks the thinker uses on its own results
Each runs `--selftest`. Three Claudes who did not write them tried in turn to break what each docstring promises; every flaw they showed by running was mended and is now a selftest line.
- `luck.py`: before a winner counts, what would the best of so many have scored with no difference at all. Says CANNOT TELL when there are too few scores to tell, or the result sits on the 5% line. `runs` counts exactly where few runs are needed.
- `sealed.py`: say the range before looking, in a log where a changed or dropped line shows; then keep score of how sure you were. Sealed predictions that could change the verdict make it CANNOT TELL. A stop mid-write is mended, not called tampering. Two at once wait for each other.
- `judge.py`: builds an exam a judge can fail (fakes that differ in the words, not in length, and not only by small words) and tallies votes: a verdict needs more than half of all judges, the dead counted.

- `left.py`: how many flaws are still unseen, from blind hunts that each looked a different way; refuses with fewer than 4 different looks.

Exit codes: 0 fine, 1 the bad outcome the docstring names, 2 CANNOT TELL (including input it cannot read).

## Still known, all small
- luck.py: above 150 runs a side `runs` uses the usual formula, which falls a little short for rare rates (0.01 against 0.05: 282 a side where about 302 are needed).
- sealed.py: the prints are plain hashes kept beside the log, so whoever can edit both can rewrite history; deleting both files, or cutting to the first line and deleting the print, looks like a new or interrupted log. Publish the newest print (`print`) when proof matters.
