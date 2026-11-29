# Brief: read-only checks of HOLD ideas (Max, 2026-11-02: "use what run did and found fully")

Read the one batch file you were given. For each row, run the cheapest honest check of the idea and write one JSON line to your output file, as you go.

Fields: `id`; `status`: RAN, NOT_RUN or NOT_FOUND; `verdict`: CONFIRMED, WRONG, UNSTABLE, ALREADY_CORRECTED, NOTHING_THERE or OPEN; `number`: the computed result beside the quoted one; `how`: the command or formula, and the source file and line you read; `why`: what would matter to Max, in one sentence.

Rules
- Everything under `C:\SLOPOG` and `C:\SLOPprotocols` is read only. Never write there or run a script from there; copy a script to your scratch folder first, and read zips in memory with Python's zipfile. Never open `C:\Users\Max\Private`.
- In the repo, change nothing except your output file. No test, config, ledger or chain is touched. No network and no downloads: an idea needing outside data is NOT_RUN and says which data.
- Compute it; don't reason it out. Exact fractions or mpmath where possible. Keep each idea under about 3 minutes; if it needs more, NOT_RUN with why. Nothing heavy: no full test suites, no backtests, no reading whole files over 5 MB (stream or seek). Free RAM is very low.
- Report a failed or skipped idea plainly. Never mark RAN without a real computation or a real read. A claim you can't test is OPEN. No trading claim comes from any of this.
- Final reply: under 40 words: counts by verdict, and the single most important finding.
