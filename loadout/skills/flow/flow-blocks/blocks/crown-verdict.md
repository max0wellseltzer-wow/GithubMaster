---
name: crown-verdict
kind: decide
does: Judge a contender on every panel at once (GHM exams and industry boards) by crownGHM's pre-registered bar.
in: last
out: CROWN.md
exits: crowned, missing, not
cost: 1
---
`python3 -B {{GHM}}/workshop/bench/crownGHM.py verdict ARM` (rivals: bare, keel, bone-ledger, spark-long; add others
with `--rivals`). Copy its whole output into CROWN.md with the date and the commit.
crowned: exit 0. Every panel is covered, quality is level or better against every rival, pooled cost is lower, and
more panels are won than lost.
missing: it names MISSING cells. Run `crownGHM.py missing ARM` and buy exactly those runs, nothing else.
not: a QUALITY, COST or WINS fault with every cell covered. The contender is beaten: write which panel beat it,
and hand that panel to `breed` as the thing to fix.
Never change the bar to fit a result. A change to the bar is its own commit that says why, made before the next verdict.
