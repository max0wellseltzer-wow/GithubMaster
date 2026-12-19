# What the bench should buy next: the first nextGHM reading of usage.txt

What this page holds: what `workshop/bench/nextGHM.py` says about every exam sheet as it is on disk on 2026-11-30,
and what that says about the bench itself. Rows: `workshop/bench/usage.txt`, graded rows only (RIGHT or WRONG).
Re-run it at any time with `python -B workshop/bench/nextGHM.py`; the draws are seeded, so the same rows give the same
lines. The method is the docstring of nextGHM.py.

## 1. The question this adds

`armsGHM.py` ranks arms by mean cost. `benchGHM.py --odds` asks whether a saving could be chance. `evolveGHM.py`
settles a bet on a change. None of them says where the next dollar of bench money should go, or when to stop.
nextGHM prices each arm per RIGHT answer with its uncertainty, and asks two things of every sheet:

1. If we picked the leader now and stopped, how much would we overpay per RIGHT answer, on average, against the arm
   that is truly best? (The expected loss of Bayesian decision theory.)
2. Which one more exam run would shrink that overpayment the most, per dollar it costs? (The value of sample
   information, or knowledge gradient.)

## 2. What it found (2026-11-30)

18 sheets as they are on disk now, $112.15 of bench runs on them.

| Finding | Sheets | What it means |
|---|---|---|
| SETTLED | 5 | headroom (haiku, sonnet) and long-cloud (sonnet): x-apex best in 97-100% of draws; plain and p13 (haiku): lean-long, 95-96% |
| OPEN | 7 | the leader is uncertain; the largest risks are read-exam (sonnet), 42.7% of the leader's price, and long-exam (sonnet), 8.0% |
| NOTHING RIGHT | 1 | wide-resume on haiku: five arms, 0 of 6 right each. There is no price per RIGHT answer to compare |
| ALONE | 5 | fewer than two arms answered every question |

Three things the older tools could not show:

1. **Every settled verdict rests on pieces that have changed since.** All five SETTLED leaders were measured before
   their pieces last changed (their pieces_sha now differs from the rows'). 46 arm-sheet pairs are in that state. The
   verdicts are true of pieces that no longer exist. The cheapest refresh of the strongest claim: x-apex on headroom,
   haiku, one run, $0.082.
2. **The most useful runs to buy are often of `bare`.** On read-exam (sonnet) the best run per dollar is bare's, not
   a preset's: every arm has one run a question, so the baseline is as uncertain as the contenders. A saving measured
   against a thin baseline is thin.
3. **A sheet nobody answers is a different problem.** On wide-resume (haiku) every arm is WRONG on every run. Ranking
   them by price per RIGHT would crown whichever failed cheapest. nextGHM marks the sheet NOTHING RIGHT and recommends
   no run on it: the sheet, its key or the model needs reading first. (This state was added after the first real run
   ranked those arms; the selftest now holds it.)

## 3. What it cannot do

- It judges arms on the questions a sheet asks. A preset that is cheaper on work no sheet asks about is invisible.
- It assumes the runs of one arm on one question are alike. A model update breaks that; it compares one model at a time.
- An arm that did not answer every question of a sheet is left out of that sheet's comparison, and listed.
- A worth under about 0.1% is draw noise.

## 4. Where it sits

It is held by `CONSTITUTION.md` articles 4 (a cheap wrong answer is a loss), 8 (evidence expires when the thing it
measured changes) and 9 (the bench spends where knowing is cheapest), and its selftest runs with
`benchGHM.py --selftests`.
