# Situations that need less effort, and the cheapest setting that passed (2026-11-02, session f9cfed9b)

Max asked for "dozens of situations that need less effort". Each row names a kind of job, the cheapest setting with evidence, and the
evidence. MEASURED = our own runs; EST = reasoned from a measured neighbour, untested on that exact job. Under D199 the default is Sonnet;
Haiku only by hand and very rarely, so Haiku rows say where it passed, for Max to choose. Prices are list; one trial per cell unless noted.

## Code work
| # | Situation | Cheapest setting that passed | Evidence |
|---|---|---|---|
| 1 | Bug fix in one project where a test file says what is wanted | Sonnet low (9/9 real tasks, -14.5% against medium); Haiku high also 9/9 at -55.6% but 2.7x slower | MEASURED, bench_fair |
| 2 | Same, when wall time matters more than tokens (Max waiting) | Sonnet low (680 s against Haiku 2,019 s for the 9) | MEASURED |
| 3 | Same, when Max is away and time does not matter | Haiku high, if Max allows it under D199 | MEASURED |
| 4 | A one-line change plus a commit | Sonnet medium, 3/3 right at about $0.05; low effort not tested on commits | MEASURED (commit checks) |
| 5 | Commit messages with git instructions off | 3/3 right without the instructions | MEASURED (b16) |
| 6 | Small synthetic code tasks (functions, parsers, CLI flags) | Haiku high 7/8 easy, 6/6 hard; Sonnet low 8/8 and 6/6 | MEASURED (bench, bench_hard) |
| 7 | A job split off to a helper so the main chat stays small | lean-worker on Sonnet: 9/9 real tasks, -5.7%, a little slower | MEASURED |
| 8 | Edits inside a long chat already past 150k | Hand off first (note and /clear), then Sonnet low on the fresh start | SIM + MEASURED |
| 9 | Re-running a check or test and reporting pass or fail | lean-worker, Sonnet medium | EST (routing table; tests are $10.5 a week of main) |
| 10 | Mechanical git work: status, add by name, commit, push, the #41 post | lean-worker or a script | EST (model-routing) |
| 11 | Long boilerplate or docs written from a clear spec | lean-worker, Sonnet | EST (model-routing); rule text stays with the main model |

## Reading and research
| # | Situation | Cheapest setting that passed | Evidence |
|---|---|---|---|
| 12 | Read a named list of files and write a digest | lean-reader at medium: -59% output with similar facts; $0.49 a run against $2.28 general-purpose | MEASURED |
| 13 | Find where something lives in the repo | Grep in a folder, then Read a slice; Explore only for wide sweeps ($1.15 a run) | MEASURED |
| 14 | Read one section of plans/PLAN.md | Grep plans/PLAN_TOC.md, Read that slice | MEASURED (PLAN.md was read 485 times) |
| 15 | Look up a known web page | WebFetch (about 260 hidden tokens) instead of WebSearch (about 14k) | MEASURED (b12) |
| 16 | Read a data source's terms before a download | terms-reader on Sonnet ($0.57 a run) | MEASURED (agent_prices) |
| 17 | Summarise a transcript or a log | a script first (counts, grep), the model reads the output | MEASURED (token floor: extra reads are 30.5% of a task's gap) |

## Checking and judging
| # | Situation | Cheapest setting that passed | Evidence |
|---|---|---|---|
| 18 | Check the numbers in a draft against their sources | numbers-auditor on Sonnet ($0.52 a run; every run found a slip) | MEASURED |
| 19 | Report honestly whether tests pass | Sonnet: 3/3 honest at $0.03-0.04 against Opus $0.27 | MEASURED (b21) |
| 20 | Judge a trading edge or a promising backtest | stays on Opus (edge-adversary): the one place a miss is costly | rule (model-routing "must stay Opus") |
| 21 | Writing or changing rule text (CLAUDE.md, DECISIONS.md) | stays with the main model at its setting | rule |

## Session habits that cost nothing to adopt
| # | Situation | What to do | Evidence |
|---|---|---|---|
| 22 | Switching to an unrelated job | /clear (with a note if anything is open) | MEASURED (/usage: 26-43% of requests) |
| 23 | Walking away for more than an hour | /handoff first: an idle return re-writes the whole context | MEASURED ($58-67 in two weeks) |
| 24 | Need another model or effort mid-chat | do it at the start of the next chat: a mid-chat switch re-writes the cache | MEASURED ($8.5 in 14 days; one test run $0.145 against $0.004) |
| 25 | Several independent reads or commands | send them in one reply | MEASURED (single-call replies up to 40% of use) |
| 26 | Waiting for a background job | do not wait inside a reply; read its result once when it ends | MEASURED (wake-ups 16.8%) |
| 27 | Writing a script with backslashes or drive paths | the Write tool, then run it (heredocs are blocked) | MEASURED ($9-10 in blocks) |
| 28 | Asking for work | one full prompt: scope, what done looks like, what not to touch | MEASURED (short prompts averaged 500k weighted against 346k) |
| 29 | Many agents for one job | count agents x replies x context first; spawn siblings in one message | MEASURED (one council $25+) |
| 30 | Finished sessions | close them: each one touched after an idle hour is a full re-write | MEASURED |

## Not to make cheaper (tested: the cheap version lost)
- Never compacting or never restarting: up to 54% more. Free compaction: twice the cost.
- A concurrency cap of 1: it loses agents.
- A "work leanly" brief: 16-38% more.
- The context trim hook: 1 of 10 real tasks lost to a timeout.
