# lace-7: is a lean session also the safe cheap default for open questions?

Run 2026-12-06, haiku, 108 runs (12 questions x 3 arms x 3 reps), 0 failed runs, at the multi-repo root `/home/user`.
Files: `open.py` (runner, grader, table), `rows.jsonl`.

## Question
lace-3, lace-4 and lace-6 showed that a lean session fixes failing tests as reliably as a normal one for about 60% of the
price. Those tasks come with a failing test that says where to look. Does lean still hold up when there is no test,
only a question about the repos? Lean drops the CLAUDE.md files, which are the repos' own maps.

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
- The arm order rotates per question and rep.

## Result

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
1. **Lean was as accurate as default, 30/36 against 29/36, at 62% of the mean cost** ($0.0036 against $0.0058).
   - Lean cost less than default on 10 of the 12 questions. It tied on cache-weight and cost $0.0002 more on
     what-maps-start.
   - On lookups it cost about half as much.
   - Dropping the CLAUDE.md maps did not cost accuracy here. Lean used more Grep and Glob calls instead: 58 and 37,
     against 1 and 0 for default.
2. **Lean lost to default on one question: cache-weight, 1/3 against 3/3.**
   - It tied on 9 and beat default on two: brain-core (3/3 against 1/3) and clinic-list (2/3 against 1/3).
   - With 3 reps per cell, a single question's difference is weak evidence either way.
3. **Cutting only the tool list (`tools`) cost more than default: $0.0073 against $0.0058, 26% more.** Measured from
   the 108 transcripts, mean per run:

   | arm | cache write | cache read | output | model calls | first call: median write / read |
   |---|---|---|---|---|---|
   | default | 16,565 | 156,721 | 1,902 | 6 | 9,612 / 13,634 |
   | tools | 23,447 | 161,913 | 1,934 | 6 | 1,324 / 16,983 |
   | lean | 10,014 | 64,264 | 1,850 | 6 | 0 / 7,221 |

   - The `tools` arm starts cheaper than default: its first call mostly reads from cache.
   - Its later calls write about 3 times as much new context to cache: about 22k tokens per run against 7k. A cache
     write costs much more than a cache read, so that difference is the extra cost.
   - Tool results are only slightly larger (14.4 KB per run against 11.6 KB), so they do not explain it.
   - Untested hypothesis: without ToolSearch, the MCP tools load in full. Something in the prompt then changes
     between turns (MCP servers finishing their connection, for example), so the cached prefix is rewritten.
   - Either way, **"fewer tools" is not automatically cheaper.** lace-8 measures tools one at a time for this reason.
4. **Open questions are hard for every arm** (7 or 8 of 12). Neither arm ever answered what-maps-start right (0/3 for
   default and lean, 1/3 for tools). The harder questions need a better question or a stronger model, not a different
   tool list.

## Limits
- One model (haiku), 3 reps, 12 questions. Graded by regular expressions, so a right answer in unexpected words scores
  as wrong.
- The repos in `/home/user` change during the day. The questions were checked against the state of 2026-12-06.
