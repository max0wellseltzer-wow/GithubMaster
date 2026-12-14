# Does retire's "COSTS" list stand above noise? (fascination-forge, 2026-12-12)

`python -B forge.py` (about 5 s; `--selftest` prints SELFTEST PASS). Reads usage.txt, writes nothing.

retireGHM lists a piece for removal when ANY of its rows says COSTS, each row judged alone by rent() at 1 in 20.
benchGHM's odds() already judges a piece's rows together (stratified exact test, Benjamini-Hochberg).

| | planted +25% (11 questions, 3 runs a side) | no effect, 10% noise |
|---|---|---|
| any row COSTS (retire's rule) | FIRED | 75/200 = 0.375 crowned: BREACHED (limit 0.096; arithmetic 1 - 0.95^11 = 0.431) |
| pooled (odds()'s rule) | FIRED | 7/120 = 0.058 crowned: CALIBRATED (limit 0.110) |

On usage.txt: reads.fence (2 of 11 rows) and reads.once (1 of 11) are what retire lists; noise alone lists a piece with
11 rows 43% of the time, and odds() calls neither. This agrees with PROOF.md's long series (no evidence either costs).

Kill log: "retire reads odds() instead of rent()" -> SURVIVOR_TO_FORWARD_TEST. Not changed here: the change to
retireGHM is its own test-first cycle and a bet (article 5), and what it lists is Max's to act on (article 12).
