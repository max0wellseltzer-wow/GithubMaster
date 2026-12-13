# lace-7: is a lean session also the safe cheap default for open questions?

Run 2026-12-06, haiku, 108 runs (12 questions x 3 arms x 3 reps), 0 failed runs, at the multi-repo root `/home/user`.
Files: `open.py` (runner, grader, table), `rows.jsonl`.

## Question
lace-3, lace-4 and lace-6 showed that a lean session fixes failing tests as reliably as a normal one for about 60% of the
price. Those tasks come with a failing test that says where to look. Does lean still hold up when there is no test,
only a question about the repos?

## Method
- Arms. Every arm is read-only: no edits, no subagents, no web. Read-only Bash is allowed, as in lace-2 v2.
  - `default`: a normal session.
  - `tools`: `--tools Read,Bash,Grep,Glob` only. Settings, CLAUDE.md files and MCP servers still load.
  - `lean`: the `tools` list plus `--strict-mcp-config --disable-slash-commands --setting-sources ""`.
- Questions.
  - 4 lookups and 2 open questions from lace-2's `ab.py`.
  - 6 new questions, answers checked by hand on 2026-12-06. Four are lookups: next-refresh, brain-core,
    assay-rejected and roundtrip-price. Two are open: clinic-list, which needs 5 of 9 names, and coroner-what.
  - Each answer is graded by code against regular expressions.
- The arm order rotates across questions: each arm goes first on 4 of the 12. It does not change between reps,
  because 12 questions is a multiple of 3 arms, so each question ran its arms in the same order all 3 times.
- `$` is the CLI's `total_cost_usd` per run, and "median calls" is the CLI's `num_turns`.

## Result (as graded at run time)

| kind | arm | runs | right | median calls | median tokens | mean $ | $ per right |
|---|---|---|---|---|---|---|---|
| lookup | default | 24 | 22/24 | 6 | 136,626 | 0.0047 | 0.0052 |
| lookup | tools | 24 | 22/24 | 7 | 168,514 | 0.0061 | 0.0067 |
| lookup | lean | 24 | 22/24 | 6 | 46,348 | 0.0025 | 0.0027 |
| open | default | 12 | 7/12 | 8 | 173,232 | 0.0080 | 0.0137 |
| open | tools | 12 | 8/12 | 8 | 209,988 | 0.0096 | 0.0144 |
| open | lean | 12 | 8/12 | 10 | 108,204 | 0.0058 | 0.0087 |
| all | default | 36 | 29/36 | 6 | 145,864 | 0.0058 | 0.0072 |
| all | tools | 36 | 30/36 | 7 | 174,542 | 0.0073 | 0.0087 |
| all | lean | 36 | 30/36 | 6 | 55,416 | 0.0036 | 0.0043 |

| question | default right | tools right | lean right | default mean $ | tools mean $ | lean mean $ |
|---|---|---|---|---|---|---|
| cache-weight | 3/3 | 1/3 | 1/3 | 0.0050 | 0.0103 | 0.0050 |
| assay-check | 3/3 | 3/3 | 3/3 | 0.0034 | 0.0049 | 0.0015 |
| brace-count | 3/3 | 3/3 | 3/3 | 0.0034 | 0.0044 | 0.0006 |
| gate-file | 3/3 | 3/3 | 3/3 | 0.0045 | 0.0052 | 0.0024 |
| what-prices-tokens | 3/3 | 3/3 | 3/3 | 0.0155 | 0.0169 | 0.0101 |
| what-maps-start | 0/3 | 1/3 | 0/3 | 0.0053 | 0.0100 | 0.0055 |
| next-refresh | 3/3 | 3/3 | 3/3 | 0.0059 | 0.0062 | 0.0023 |
| brain-core | 1/3 | 3/3 | 3/3 | 0.0066 | 0.0074 | 0.0027 |
| assay-rejected | 3/3 | 3/3 | 3/3 | 0.0038 | 0.0055 | 0.0013 |
| roundtrip-price | 3/3 | 3/3 | 3/3 | 0.0054 | 0.0051 | 0.0039 |
| clinic-list | 1/3 | 1/3 | 2/3 | 0.0063 | 0.0070 | 0.0053 |
| coroner-what | 3/3 | 3/3 | 3/3 | 0.0049 | 0.0045 | 0.0022 |

## What this says
1. **In this sample lean showed no sign of losing accuracy: 30/36 against default's 29/36, at 61% of the mean cost**
   ($0.0036 against $0.0058).
   - Lean cost less than default on 10 of the 12 questions, and $0.0001 more on the other two (cache-weight and
     what-maps-start).
   - On lookups it cost about half as much.
   - 36 runs a arm and 4 open questions are too few to call lean "as accurate" or "safe" on open questions in general.
2. **Two answer keys were too narrow. Regraded, the order does not change.**
   - cache-weight accepted only `usageGHM.py`. Every lean and tools answer scored wrong named `bill.py` with
     `prices.json`, which also prices a 5.5 cache read at 0.05 of input. That is a fair answer.
   - brain-core accepted only `session_start.py`, the file brain's CLAUDE.md names. The start hook brain's settings
     actually register is `.claude/hooks/fractal.py`, which is what default's two "misses" named.
   - Accepting both answers: lean 32/36 ($0.0040 per right), tools 32/36 ($0.0082), default 31/36 ($0.0068).
   - So lean did not lose cache-weight, and its brain-core "win" over default was the same key problem.
3. **The CLAUDE.md maps were not really in play.** At `/home/user` no CLAUDE.md loads at start. A repo's CLAUDE.md
   arrived mid-session, after a file in that repo was read, in 6 of 36 default runs, 12 of 36 tools runs and 0 lean
   runs. So this study says little about what dropping the maps costs; that needs runs started inside a repo.
   - Both restricted arms searched with the Grep and Glob tools (lean 58 and 37 calls, tools 43 and 34), where default
     used grep and find through Bash (Grep 1, Glob 0). That follows from the tool list, not from missing maps.
4. **Cutting only the tool list (`tools`) cost more than default: $0.0073 against $0.0058, 25% more.** Measured from
   the 108 transcripts, mean per run:

   | arm | cache write | cache read | output | model calls | first call: median write / read |
   |---|---|---|---|---|---|
   | default | 16,565 | 156,721 | 1,902 | 6 | 9,612 / 13,634 |
   | tools | 23,447 | 161,913 | 1,934 | 6 | 1,324 / 16,983 |
   | lean | 10,014 | 64,264 | 1,850 | 6 | 0 / 7,221 |

   - The `tools` arm starts cheaper than default: its first call mostly reads from cache.
   - Its later calls write about 2.4 times as much new context to cache: a mean of 20.2k tokens per run after the first
     call, against 8.2k. A cache write costs much more than a cache read, so that difference is the extra cost.
   - Tool results are only slightly larger (14.4 KB per run against 11.6 KB), so they do not explain it.
   - Likely cause, not checked call by call: both arms get about 2.3 deferred-tool-list updates per run, but the
     tools arm's are 4 times larger (33 KB against 8 KB per run in the transcripts). Each update changes the prompt,
     so more of it is written to cache again.
   - Either way, **"fewer tools" is not automatically cheaper.** lace-8 measures tools one at a time for this reason.
5. **Open questions are hard for every arm** (7 or 8 of 12). No arm reliably found the key files for what-maps-start
   (0/3, 1/3, 0/3). The answers listed CLAUDE.md, README and graph-report files that the key does not accept. Whether
   a stronger model or a sharper question would help was not tested.

## Limits
- One model (haiku), 3 reps, 12 questions. Graded by regular expressions, so a right answer in unexpected words scores
  as wrong.
- The repos in `/home/user` change during the day. The questions were checked against the state of 2026-12-06, and
  the two keys above still slipped through.
- The harness and its growing `rows.jsonl` sat inside the searched tree. 31 runs saw the study folder's path, and 5
  tool results held JSON rows with an `arm` field (4 of those runs were right). Some answers may have leaned on earlier
  rows. Future runs should keep keys and rows outside `/home/user`.
