# w_prices: the Sonnet and Haiku price fix (2026-11-01)
Cause: mine1.py, mine2.py and agent_prices.py used Sonnet (2.4, 3, 4.8, .12, 12) and Haiku (.8, 1, 1.6, .04, 4). The real table (tools/cost_truth.py lines 22-23) is Sonnet (2, 2.5, 4, .1, 10), Haiku (1, 1.25, 2, .1, 5). Fixed in all three, rerun.
The rerun also sees about 8 more sessions and 4 more agents than the first run (transcripts grew), so a change below is price fix plus new data, not price alone. Old outputs were copies of the earlier evidence files.

| Number | Old | New |
|---|---|---|
| Total spend since 10-24 (mine1) | $1,127 (149 sessions) | $1,114 (157 sessions); mine2 $1,130 to $1,117 (111 sessions) |
| general-purpose total | $378 (124 agents) | $361 (125) |
| general-purpose median / p90 | $2.34 / $5.38 | $2.28 / $5.38 |
| lean-worker median / p90 / total | $0.39 / $4.77 / $35 | $0.24 / $3.97 / $30 (29 agents) |
| lean-reader median / p90 / total | $0.59 / $1.21 / $32 | $0.49 / $1.01 / $28 (49 agents) |
| Explore median / p90 / total | $1.15 / $2.04 / $15 | $1.15 / $2.04 / $15 (no Sonnet or Haiku in it) |
| Sessions with 6+ agents | 6 of 22 | 7 of 22 |
| Dollars per commit command | $3.95 (1,130 / 286) | $3.63 (1,117 / 308) |
| Hand-class share (b8ac0e3c b8d0643a 0219dacf ac5d97f1 246047f5 612018fd 3be599ca) | 16% ($183 of $1,130; 55+38+23+16+15+6+30) | 15.8% ($177 of $1,117; 52+36+22+16+15+6+30). Still "about 16%" |
| Two top sessions (1dc5b89b + b0f113f4) | 41% ($307+$153) | 39% ($282+$153) |
| mine1 class split | token-study $752, tooling $297, other $77 | $734, $302, $79 |

mine1's "dollars per commit overall" line ($8.26 on 135) counts only commits the session named in Bash; mine2's $3.63 counts commit commands and land.py too, and is the figure the ledger uses.
Files changed: pipeline/mine1.py, mine2.py, agent_prices.py (price line); skill-library/token-thrift/agent_price.py (PRICES, lean-worker text $0.24, "7 of 22"); selftest passes unchanged (it checks "$9 list", and 4 x $2.28 = $9.12). Axis ledger rows updated.

## Goal 70 payback: spend of the seven token-study sessions against savings live and measured
Spend: $177 list (seven hand-classed sessions, 10-24 to 11-01).
Savings live and measured in lean-experiments.md ("Applied"), put in dollars from reply counts since 10-24 (about 7,450 main replies, 6,470 subagent replies, 157 sessions):
- Git instructions off plus shorter agent descriptions: 1,738 tokens a start. As cached reads on every reply (main Opus/Fable about $2.6, subagents on Sonnet about $1.1) plus one write per session (about $2): upper bound about $6 across the whole period, and these went live late, so the real figure is lower.
- `lean-reader` medium effort: 59% less output, one test. Lean-reader's whole spend is $28, so under about $5 if it held; not proven.
- Hook time (100-300 ms a hook, chain 2,277 to 1,332 ms), `no_test_weakening` timeout, status line cue, free note, compact_warn removal: no token or dollar figure measured.
Measured and live: about $6 to $11 at most, against $177 spent. It has NOT paid back, and by this file's own numbers cannot for a long while (roughly $1 to $2 a week at this rate).
Not counted because it is outside lean-experiments.md: the axis ledger lists Sonnet as subagent default as LIVE at 14.9% (5-24%) of subagent cost. Subagents cost about $440 in the period, so that would be about $65 a week if it holds; it is the only live saving large enough to pay the $177 back, in about 3 weeks, and it is a price ratio, not a before/after measurement. The dead list (about 11 ideas) also stopped spend on those ideas, which is not a saving to book.
