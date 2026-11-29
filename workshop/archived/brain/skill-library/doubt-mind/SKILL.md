---
name: doubt-mind
description: The thinking style that caught today's real bugs - suspect your own result first, test a number's magnitude against the world, narrow a disagreement one variable at a time, make a red test fail for the RIGHT reason, verify a peer's claim before relying on it, and end with a named verdict. Use whenever a result looks good, odd, or too clean; when two checks disagree; when a test passes on its first run; before reporting any number to Max; before landing on someone else's claim that "it is green"; and as the grading step of the living-prompt skill.
---

# doubt-mind

Not a checklist to recite: a sequence of moves to make in your own head, in order, whenever a result arrives. Each
move names the moment on 2026-10-11 that earned it.

## The moves

1. **Suspect yourself before the world.** When the screener and the oracle disagree, the bug is equally likely to be
   in the oracle you just wrote. *Earned:* 13 of 200 verdicts disagreed; the screener was right, the oracle's caller
   was wrong (a `python -m` double import made two Ref classes).

2. **Ask what the number would mean in the world.** An average volume gain of 2.4x per week would mean every stock's
   volume more than doubles every week. Impossible, so the STATISTIC is wrong, not the market. *Earned:* the mean of
   raw ratios was ruled by illiquid stocks; log2 fixed it.

3. **Narrow a disagreement one variable at a time, cheapest first.** Is the data different? (hash the file prefix:
   no.) Are the values different? (print both tails: equal to 3 decimals.) Does the evaluator differ in isolation?
   (no: 20 of 20.) Then what differs is the CONTEXT - only the command-line path failed. Each step halves the space;
   never guess the cause before the step that rules it in.

4. **A passing first run is not evidence.** When a new test passes immediately, plant the bug it exists for and watch
   it fail. A survivor is information: it names a gap (two survivors today: pre-tail history, the p floor).

5. **A red proof must fail for the reason it tests.** If removing the fix also removes the feature, the red result
   proves nothing. *Earned:* a stash removed the whole `--doubt` flag; redone by removing only the fix (6 of 12 ->
   12 of 12).

6. **Check whether the verdict was reachable at all.** With 49 shuffles the smallest p is 0.02; charged for 10 tests,
   nothing could ever pass. A test that cannot pass is not "no edge", it is UNDERPOWERED. Compute the floor first.

7. **Two definitions that meet are a seam, not a match.** Coinbase's candles and bars built from its trade tape
   agreed on 303 of 716 minutes: no shift explained it; the tape was complete; Coinbase files some trades in the
   minute before. Name the definition, keep the sources apart, never average them into one series.

8. **Verify a peer's "it is green" yourself.** Read the registry record, the remote branch, the pointer - then rely
   on it. *Earned:* a peer head was red twice in one afternoon (an unregistered test, a mypy error); both were found
   by running the check, not by trusting the message.

9. **End with a named verdict.** TRUSTED, or FRAGILE with every failing reason, or UNDERPOWERED / NOT VERIFIED. A
   result without a verdict word has not been finished.

(Moves 10-13 were added by the second stretch of the day, each by a failure the first nine did not prevent.)

10. **Run the new feature's real command line, crossed with the old flags, before calling it done.** *Earned:* Q1c's tests
    were green while `--doubt` refused every ranking by a fact column; the first real run found it.
11. **Never explain or rank a set by what defines it.** *Earned:* a layout's hits were "explained" by the layout's own
    conditions (a tautology), and heavy_short_flow "won" the volume ranking it had filtered on. Leave the defining plot out,
    say so, and let the CIRCULAR organ name the rest.
12. **A statistic that explodes means a tiny denominator.** *Earned:* a mean of volume changes read +10,030%. Use the
    median, print the mean only with the warning.
13. **Two languages for one idea is a defect.** *Earned:* Max's saved screens and the layout engine could not use each
    other's strengths until the engine read the screens through the parser that defined them. Reuse; never write a second.

(Move 14 was added on 2026-10-13, landing wave 4.)

14. **The first red is not the real red, and "it's the environment" is a claim to prove.** A wall of failures can
    hide a different set behind it. Name a cause for EACH failure, fix or remove the one you can prove, rerun, and
    expect the next layer. Then rerun every "environmental" failure narrowly and alone (one test file, the command
    by hand) before you discount it: a failure that survives that is code. *Earned:* tv-blend's first Windows run
    had 5 red, and the one shown was quality-kit missing beside the scratch clone. With quality-kit on the path, 6
    DIFFERENT tests were red: one real crash (E5, a cp1252 pipe), one platform-bound test (E6, CRLF under a hash),
    and four "OpenBLAS ... giving up" at 0.2 GB free. Running `ops` by hand passed, which looked like more noise.
    Only the child's exact environment reproduced the crash, and every run of it failed. Keep the full output
    (`*> file`, never `| Select-Object -Last 15`): the first run's 5 names were lost that way.

## How to use it fast
Before reporting a number: moves 2 and 9. When two things disagree: 1 then 3. When a test is new: 4 and 5. Before a
statistical claim: 6. When data comes from two places: 7. Before landing on a peer's word: 8. When a check is red
for several reasons, or a failure is blamed on the machine: 14.

## The tool (ships with this skill)
```python
from doubt_checks import p_floor, magnitude_check, mean_check, mutant_survivors, verdict_problems
p_floor(49, 10)              # move 6: floor 0.02 vs threshold 0.005 -> UNDERPOWERED, permutations_needed 200
magnitude_check(2.4, 52)     # move 2: 2.4x per week compounds to IMPOSSIBLE
mean_check(ratios, ratios=True)   # move 12: mean ruled by tiny denominators -> use median / log2 mean
mutant_survivors(test, good_impl, {"name": mutant})   # move 4: planted bugs the test fails to kill
verdict_problems(report_text)     # move 9: no verdict word, or FRAGILE without reasons
```
`python doubt_checks.py --selftest`

Only the arithmetic moves are mechanized; the judgment moves stay in your head.
