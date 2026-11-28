---
name: xbt-btc-alias-sweep
description: Finds places where Kraken's XBT ticker and the common BTC ticker are treated as different assets or silently dropped in a join. Use this whenever a pair list from one source meets another.
---

# xbt-btc-alias-sweep

1. Run `grep -rnE "XBT|BTC|XDG|DOGE" tv-screener/screener tv-harvest/harvest` from the repo root. It prints every ticker literal and alias in both folders.
2. Build the set of pair names from the Kraken files and from another source in the repo.
3. Join them with and without an alias map (XBT to BTC, XDG to DOGE), and print the unmatched names on each side.
4. List the unmatched names that the alias map rescued.

Parents: crossmatch (one-to-one matching) x bloom-filter (cheap membership test) x TRIAGE-never-guess-a-definition

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
