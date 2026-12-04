# How much real finding could a script have done first? (2026-12-04)

What this page holds: an upper bound on how far the driver result (`../2026-12-04_lace-3-code-drives`: one scripted
model call, 4 to 8 times cheaper than a session) carries over to everyday sessions. It sorts every find call in
real transcripts by what a script could have known before the model started.

## How

`shape.py` reuses `roundtrips.py` (kinds and prices, usageGHM weights). Each tool call in a find call goes into one
bucket per command segment (`cd x && git status | head` counts as git; pipe filters count as nothing):

- **Prefetchable:**
  - run: tests or a selftest
  - git: repo state
  - named: a file the first message names
- **Not prefetchable:**
  - search: grep, find, ls, Glob, ToolSearch
  - chained: reads a file that only an earlier result revealed
  - doc: a README or rule file the model chose to open
  - compute: an inline `python -c` analysis
  - other

A call's price is split evenly over its tool calls. "Prefetchable" assumes the script always guesses right, so it is
a ceiling.

**Corpus:** the only real work in this container. The headless bench runs are left out (`--skip-headless`), because
their questions were written for a bench. That leaves:
- this session's own main transcript: research, bench building, commits;
- its 40 helper-agent transcripts, from the neural-lace run, the start-load audit and fixture building.

Max's own sessions are not on this machine. Saved outputs: `main.txt`, `helpers.txt`.

## Results

| bucket | main session: share of find | helper agents: share of find |
|---|---|---|
| run | 1.8% | 2.2% |
| git | 8.9% | 4.4% |
| named | 0.0% | 1.4% |
| search | 26.2% | 28.6% |
| chained | 10.3% | 11.2% |
| doc | 13.1% | 4.7% |
| compute | 27.5% | 29.3% |
| other | 12.2% | 18.2% |
| **prefetchable** | **10.7% of find = 4.5% of all priced** | **8.1% of find = 3.7% of all priced** |

Find calls were 42% (main) and 46% (helpers) of priced cost.

## What it says

- **The driver's win does not carry over to open work.** At most about a tenth of finding, and 4 to 5% of all cost,
  is something a script could have handed over first. The driver wins only when the task arrives already shaped:
  a failing test names the files.
- **Most finding is genuinely open.** Search plus chained reads are about 37 to 40% of find cost. That agrees with
  the map A/B (`../2026-12-04_lace-2-map-ab`): a card did not shorten targeted lookups either.
- **The surprise: compute.** About 28% of find cost, and 12 to 14% of all priced cost, is the model writing a
  one-off `python -c` analysis: counting rows, tabulating transcripts, checking a JSON. Those scripts are thrown away
  and written again in the next session. Turning repeated analyses into kept tools (as `roundtrips.py` and this
  `shape.py` are) looked like a lace strand the day's workflow had missed, so it was counted (`repeats.py`,
  `repeats.txt`):
  - Of 201 inline scripts, 38 fall into 14 clusters of near-copies (Jaccard ≥ 0.5 on word 4-grams).
  - Only 3 of those clusters span more than one transcript. One of them is the same probe run by parallel helpers;
    one reads `~/.claude.json`.
  - The rest are a fix-and-rerun inside one session.

  So the compute share is real, but in this corpus the analyses do not recur. **A kept-tools strand is not
  supported.** Each analysis is new work, not rework.

## Limits

- One session family, research-heavy, not a typical coding day.
- The buckets are regex rules: a quoted fragment inside a command can land in "other". The selftest covers 11 command shapes and the headless filter.
- "named" only catches a file name that is literally in the first message.
