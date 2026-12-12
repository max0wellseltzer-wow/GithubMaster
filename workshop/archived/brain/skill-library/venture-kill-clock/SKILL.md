---
name: venture-kill-clock
description: Parse each venture's Test and Kill clauses into a deadline and a threshold and list the ventures past their kill date with no verdict, the ones approaching it and the ones with no kill clause. Use this whenever Max asks which ventures should be killed or are overdue for a verdict. Pairs with promise-ledger and sunk-cost-check.
---

# venture-kill-clock

Mined evidence: every venture card in memory `autotrade-ventures.md` names its kill, for example V10 "Kill: <5 attendees" and V03 "Kill: no paid req in 60d". A kill clause only works if someone notices when the clock runs out. This tool is that someone.

## The tool (ships with this skill)

`kill_clock.py` - pure stdlib, selftest 9/9, read-only.

```
python kill_clock.py MEMORY/autotrade-ventures.md C:/Autotrade/ideas/ingested/money_ideas_v2_80cards_2026-10-07.md
                     [--extra plan_or_ledger.md ...] [--today 2026-10-16] [--soon 14] [--prefix V] [--json]
python kill_clock.py --selftest
```

What it parses:
- **Card formats:** deck cards (`### V10 ...`, `Cheapest test:`, `Kill:`) and memory bullets (`- V10 ... Test: ... Kill: ...`). Cards from both are merged by id.
- **Window:** `60d`, `30 days`, `2 weeks`, `a month`.
- **Threshold:** `<5 attendees`, `fewer than 20`, `after 3 submissions`, `below median`, `no paid req`.
- **Start date:** `STARTED (2026-10-07)` or `started 2026-10-07`, from the card or the `--extra` files.
- **Verdict:** a line naming the id with KILLED, KEPT, PASSED, VERDICT, DROPPED, SHELVED or GRADUATED.

Statuses:
- OVERDUE: past the deadline with no verdict.
- APPROACHING, RUNNING.
- NOT STARTED: a timed kill, but the clock never started.
- NO DEADLINE: a count-only kill.
- NO KILL.
- VERDICT.

Real run (2026-10-16) on the memory file and the 80-card deck, plus the V01 plan and WHAT_MAX_ASKED_FOR as extras. All 22 ventures have a kill clause:
- **0 overdue.**
- V01 is RUNNING: started 10-07, 30 days, deadline **2026-11-06** (21 days left), kills at 5 applications without acceptance.
- 12 have a timed kill but were never started.
- 9 are count-only, with no deadline: V02, V07, V10, V12, V14, V18, V19, V20, V22. They can never become overdue, so put a date on them.

## Uses and limits

- It only knows what is written down. A venture Max launched but nobody recorded reads as NOT STARTED. Add `VNN STARTED (date)` lines to a ledger and pass it with `--extra`.
- Verdict detection is keyword-based.
- Threshold parsing is a best effort (shown verbatim beside the parsed number). The tool does not judge whether the threshold was hit; it only reports the clock.
- Instant.
