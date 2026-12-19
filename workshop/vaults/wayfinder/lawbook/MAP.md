# Map: lawbook

Made 2026-12-18 by workshop/build/makeGHM.py. How a map works: workshop/vaults/wayfinder/VAULT.md.

## Destination

a lawbook of falsifiable, fitted laws of agent work, each one an equation with a kill test, a forecast score and a price calculator, read by scientists, sessions and buyers

**The idea.** GHM holds 10,985 measured runs in `workshop/bench/usage.txt`, and each bench tool answers one question
from them. A lawbook turns them into laws: short equations about how agent work behaves, fitted on the rows, each
stating where it holds and what result would kill it. A law is kept only while it keeps predicting runs it has not seen.

**One law, three readers.**
- A scientist reads the fit: equation, constants, held-out error, validity range, and the log of every time it was tested.
- A session asks it at a decision point (cut now? which model? add this piece?) and gets an answer with an error bar.
- A buyer gets a price: people, sessions a day and task mix in, dollars a month and the first piece to pay back out.

**What keeps it honest.** Each law bets in `forecasts.txt` before every bench run (`forecastGHM.py` scores it). A law
that scores worse than guessing the plain average is retired, and its retirement stays in the book. Another repo,
model or harness can run a small replication kit and send back a row that confirms or refutes the law there.

**First sign it works** (measured 2026-12-18, read-only, log-log least squares on `usage.txt` rows with turns > 1):
cached tokens read grow as turns^0.78 on sonnet (4,999 rows, r2 0.63), turns^0.92 on haiku (3,191 rows, r2 0.78) and
turns^0.79 on fable (139 rows, r2 0.83). Fits on alternate halves of the rows agree within 0.01 (sonnet), 0.03
(haiku) and 0.06 (fable). Not yet split by sheet or arm; ticket 02 does that.

**Done when:** one command prints at least five live laws, each with held-out error and a forecast score better than the
average-guess baseline over at least two bench runs; a session can ask one; a price sheet prints from them; and
Max says yes.

## Notes

- Tickets: `NN-<slug>.md` beside this file, made with `python -B workshop/build/makeGHM.py ticket lawbook <slug> "<question>" --type <type>`.
- What can be worked now: `python -B workshop/build/makeGHM.py frontier lawbook`.
- Settled with Max while charting: (his words, quoted, with the date)

## Decisions so far

- [01-law-record](01-law-record.md): Record = name, form, x/y, stratum, train a/b, b_test, resid_sd, x_range, n, skill, kill, usage_sha, date, retired: workshop/bench/lawGHM.py, laws.txt
- [02-seed-laws](02-seed-laws.md): 15 seed laws on a held-out half, strata by arm/sheet/model; sonnet cost law skill +0.38 breaks within arms: workshop/bench/laws.txt
- [03-standing-bets](03-standing-bets.md): lawGHM bet writes the cost law's bet in forecastGHM format, no bench run so no score yet: workshop/bench/lawGHM.py
- [04-session-ask](04-session-ask.md): lawGHM ask: under 100 tokens with 68% range, cost~turns[haiku] 20 turns $0.023: workshop/bench/lawGHM.py
- [05-price-sheet](05-price-sheet.md): lawGHM price: dollars a month with range plus arms paying back vs bare; install-hours row missing: workshop/bench/lawGHM.py
