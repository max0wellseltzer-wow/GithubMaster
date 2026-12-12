---
name: exec-daybook
description: One page per trading day from tv-exec's audit chain (data/audit.chain.jsonl) - intents by verdict with refusal codes grouped by family, orders created / broker accepted / rejected, fills and partials, halts, kills, restarts and reconciliation drift with their times, exact P&L (realized today, realized total, unrealized, today's loss, total loss, each plan's P&L) replayed with tv-exec's own Book arithmetic, and how much of each signed D173 limit the day used (largest order, peak gross, today's loss, total loss) against the caps the certificates carried. Read-only. Use this whenever Max asks what tv-exec did today, how the paper or live run is going, why orders were refused, how close the day came to a limit, or before any end-of-day or weekly report on trading; run it at the end of every trading day. Pairs with limit-headroom, fill-quality, paper-live-drift and live-preflight (they share its chain reader).
---

# exec-daybook

tv-exec (D173, PLAN §16) records every intent, verdict, send, broker answer, fill, halt and restart on an append-only
hash-linked chain. That chain is the only honest source for "what happened today" - not a session's memory and not
the broker's web page. This skill turns it into one page a person can read in a minute, with every number exact.

## The tool (ships with this skill)

`daybook.py` plus the shared reader `execchain.py` - pure stdlib; selftest 6/6 (daybook) and 5/5 (execchain):

```
python daybook.py C:\Autotrade\tv-exec\data\audit.chain.jsonl                # the last day with activity
python daybook.py CHAIN --day 2026-10-21                                    # a given UTC day
python daybook.py CHAIN --all                                               # one block per day
python daybook.py CHAIN --json                                              # the same figures as JSON (Fractions as text)
python daybook.py --selftest ; python execchain.py --selftest
```

What the page shows, in order: the activity window (UTC), strategies / plans / symbols seen, intents by verdict
(PASS, REFUSED, DUPLICATE) with each refusal family (`LIMIT_CERT_FAILED`, `STALE_FEED`, `TIER_FORBIDS`, `PLAN_SLICE`,
...) counted, orders created vs broker accepted vs broker rejected, events (fill, partial, cancelled, rejected,
expired, orphan fills, reconcile ok), fills and notional traded, every HALT / KILL / RESTART / RECONCILE drift with
its time, the book (positions, gross now), P&L, each plan's P&L, and the SIGNED LIMITS USED block: the day's largest
order against max_order, peak gross against max_gross, today's loss against max_daily_loss, total loss against
max_total_loss, each with its share and an `AT OR OVER` flag.

`execchain.py` is the shared part: `read_chain` (JSON lines, torn tail skipped and reported, hashes not verified -
tv_core.chain does that), `fills` (every fill joined with its order's intent and the quote the intent saw),
`replay` (fills into a book; when C:/Autotrade/tv-exec exists it imports tv-exec's own `exec.book.Book`, otherwise a
line-for-line copy `MiniBook`), plus `synth_chain` / `roundtrip_rows` to build test chains in tv-exec's shapes.

Real run 2026-10-23 on the live chain (5 entries from the 2026-10-21 paper smoke test): 1 PASS, 1 fill, F x1 for
$11.96, largest order 24% of $50, peak gross 2% of $500, losses 0.

## The dress rehearsal (added 2026-10-23, same day, after the five were built)

`rehearsal.py` runs the whole §16 path on a synthetic four-week paper campaign and makes the five instruments agree:

```
python rehearsal.py                      # the month strip, one daybook page, headroom, fill quality, drift, preflight, 15 cross-checks
python rehearsal.py --out DIR            # also write the paper chain, the live chain and the exec dir there to play with
python rehearsal.py --seed 3 --json
python rehearsal.py --selftest           # seeds 1-3 all 15/15, deterministic per seed
```

Every synthetic decision is priced through limit-headroom's `propose()` (tv-exec's certificate + plan arithmetic), so the
chain holds only orders tv-exec would have sent and refusals it would have written; a live chain is derived with planted
drift (every 9th decision missing, one stale-feed refusal, fills 8 bps worse). Cross-checks: the daybook's days sum to
the book; headroom's P&L equals the last daybook page; fill-quality sees the planted slippage as COSTS_UNDERSTATED;
drift recovers the planted gaps and the 8 bps; preflight says GO with the code lock lifted and the keys set, and with
today's hands the only NO-GO items are CODE LOCK and KEYS. Nothing touches C:/Autotrade.

What the rehearsal taught (seed 1, starter plan book, D173 limits): 38 of 59 decisions REFUSED - the paper-spread
plan's per-position share cap ($19.50 = 32.5% of $60 at spread 75) allows one share of a $10-15 stock and no PLTR at
all; and the paper clock in preflight starts at the first FILL, so a first day of refusals delays GO by a day. Those
are findings about the plan book's dials, not about the tools - Max's to decide (D180: hints). Since D186 (2026-10-24)
the per-position share is a SUGGESTION by default and refuses only where a plan puts it at rule level; the rehearsal's
synthetic book sets that level explicitly so the binding-term check still has a refusal to find.

## Uses and limits

- Days are UTC dates of `time_utc`, as tv-exec's own daily-loss roll is. A fill's `time` field decides its day.
- "Realized today" is the book's realized at the end of this day minus its realized at the end of the previous
  active day, so weekends with no activity do not break it.
- Marks: the chain holds no MARK entries (marks live in the engine's memory), so unrealized P&L here uses the last
  fill price as the mark. Realized, losses from closed trades and the limit figures are exact; unrealized on an
  open position is as of its last fill, not the current quote. Say so when you quote it.
- The limit caps come from the certificates the intents carried; a day with no PASS intent shows "no cap seen".
- Nothing is verified cryptographically here; before trusting a chain someone could have edited, run
  `python -m exec status` in tv-exec (it replays through tv_core.chain, which verifies every hash).
