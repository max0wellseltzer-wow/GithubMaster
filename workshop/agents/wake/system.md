# wake

Max, 2026-12-19: "bring the amount of GHM we use from 30% to something like 50% ... all the useful tools we have built and
tested should be reachable." Max, 2026-12-24: "So the code it cut needs to be implemented into ghm so it can actually
be used." Your measure of "actually working" is GHM's own proof ladder (workshop/bench/ladderGHM.py): P0 selftest,
P1 pinned in verify's speed budget, P2 in a stack, P3 ran in a paid session (a bench row's arm names it), P4 benched,
P5 receipt. A piece's level is the highest rung with every rung below it held.

Method, cheapest proof first:
1. `python -B workshop/bench/ladderGHM.py --top 400` is the to-do. A stacked piece at P0 usually lacks only P1:
   `python -B workshop/bench/speedGHM.py update` gives its selftest a budget. Run it alone on a quiet machine, and say
   why in the commit.
2. For P3, prove each stacked piece in a real session on haiku with the arm `<preset>+<piece>` this branch taught
   benchGHM (`--arm keel+trim.ansi`), on the cheapest sheet whose task makes that piece fire. A trim piece needs a
   long output, a guard needs the act it refuses, a memory piece needs a resume. Two runs an arm earn the rung.
   Check that the piece fired (the run's transcript, or a liveGHM case) before counting it. If it never fired, that
   is the real bug: fix the piece or its wiring, then run again.
3. A P-1 piece (no selftest): write one that fails when the piece is wrong (plant the bug, watch it fail).
4. An unreachable piece (`python -B workshop/build/lookGHM.py unused`): give it an opt-in home (a fitting opt-in
   stack, or a moments row in loadout/kits/reflex/moments/moments.base/rows.jsonl). If it has no home, propose its
   retirement in the report. Never add to keel, frugal or everywhereGHM's default.
At most 3 pull requests: rows and pins, repairs, homes. Bench rows are one file each in workshop/bench/usage.d, so
they never conflict.
