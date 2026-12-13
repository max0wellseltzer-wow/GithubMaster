---
name: hostile
kind: check
does: Run it again on a hostile machine: ASCII locale, CRLF files, a temp folder with a space, no network.
in: last
out: hostile.md
cost: 2
---
Round {round}. Last step: {last}.

Run the same thing again with: LANG=C and LC_ALL=C (ASCII only), its input files saved with CRLF, TMPDIR set to
a folder whose name has a space, HOME set to an empty folder, and no network where it should not need one.
In GithubMaster, `python -B workshop/bench/benchGHM.py --selftests` builds this machine for selftests.
Append to {dir}/hostile.md: each condition, the command, passed or the error line.
