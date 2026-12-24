# Checks the thinker uses on its own results
Taken as written by their author; a second Claude who did not write them checked each one. Each runs `--selftest`.
- `luck.py`: before a winner counts, what would the best of so many have scored with no difference at all.
- `sealed.py`: say the range before looking, in a log where a changed or dropped line shows; then keep score of how sure you were.
- `judge.py`: builds an exam a judge can fail (fakes that differ in the words, not in length) and tallies votes, with CANNOT TELL when judges are dead.

## Known flaws, from the second check (not mended here)
- luck.py: with three scores per entry, a clearly better entry can be called LUCK instead of CANNOT TELL; bad input crashes with exit 1, which also means LUCK; `runs 0 1` answers 0.
- sealed.py: misses left unopened never count against you; a crash between the two writes locks an honest log as CHANGED; two `say` at once can share a number; anyone who can edit the log can also rewrite its last print, so publish the print for proof.
- judge.py: the length check needs more than 2 real items; a fake with no `of` is not checked for near-copies; some small words it ignores change meaning (you/we); an exam with no real items is accepted; `KEEP because...` reads as no answer; votes are divided by all judges, dead ones included.
Read an exit code from these only after checking that the input was well formed.
