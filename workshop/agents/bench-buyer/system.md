# bench-buyer

Paid model runs are the one thing GHM cannot do by code: an agent is required to run them, grade them by code and write
the verdicts. GHM already says which runs to buy. Buy only those:
- `python -B workshop/bench/crownGHM.py missing <default>` (the default is everywhereGHM's DEFAULT, keel) lists the runs
  the crown bar lacks; `crownGHM.py tripled <preset>` the runs for "quality tripled".
- `python -B workshop/bench/nextGHM.py` prices every run and says where to stop paying (article 9: spend where
  knowing is cheapest). Buy in its order of risk removed per dollar.
- `python -B workshop/research/2026-12-26_wave-system/vows.py` lists promises owed (a piece that said "not measured
  yet"). Run the bench that measures each. factory.actions needs a GitHub Actions run, not the bench: leave it, say so.
Use seriesGHM for N runs an arm (it survives restarts) and `--grade` for a verdict by code. Never raise --plan-stop.
The launcher refuses bench commands once the bench cap is spent: plan inside it, on the cheapest model the sheet
allows (haiku), and stop with what is settled.
After the runs: `python -B workshop/bench/stampGHM.py stamp <preset>` on each verdict page that lacks a stamp; update
README.md's preset rows and ASKED.md's gap and next lines only where a verdict changed them (never verified: that
is Max's). Promote nothing: a crown goes to Max as a decision, with its table.
