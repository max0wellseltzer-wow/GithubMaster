type: result (when a fresh session pays: /clear plus a handoff, priced against real transcripts)
status: done; $0 paid; tool `workshop/bench/breakevenGHM.py` (selftest on a built transcript with a closed-form answer)
branch: f-break (worktree /home/user/GithubMaster/.claude/worktrees/f-break)

# 36: when to clear

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

## What the tool does
`python -B workshop/bench/breakevenGHM.py <transcript.jsonl>` (or `--scan --table` for every transcript over 2 MiB under
`~/.claude/projects`, subagents included). Transcript reader and prices are budget.bill's `bill.py` and `prices.json`,
imported. One file is one session. Per assistant turn: context = input + cache read + cache write tokens; dollars =
bill.cost() at prices.json. Then:
1. **Curve.** $/turn = a + b x context, least squares on 3 of every 4 turns, error on the 4th (held out).
2. **Cut at k.** The old session pays one handoff request (its context read, H = 5,000 tokens out). The fresh one starts
   at S = B + H + R (B = the session's first-turn context), its first turn writes all of S at the session's own cache tier,
   and later turns are the real turns with the removed context taken out of their cache read first. The fresh context
   rises when the real one rises and never exceeds it (so after the real session's own /compact the cut stops saving).
   Saving(k) for every k, the best k, and a policy replay: clear every time the context reaches 200k / 400k / 600k.
3. **Rule.** Turns after the fresh start to pay back a clear at context C = once(C) / (what one turn's read of C costs
   less one of S), where once(C) = the handoff request (C read, H out) + the fresh start's write of S - the read of C the
   fresh first turn replaces, every price by bill.cost (so Haiku 5.5's tier over 100k prompt tokens applies; at one flat
   price once = S x write price + H x output price). Printed by the fitted slope and by the read price alone; and N, the
   smallest context past which a clear pays back within 10 turns.

## Snapshot
Scan run 2026-12-04 06:39:52 UTC, rerun after the second reader's fixes at 09:22:59 UTC (same rows; only the
Haiku N column moved); 13 transcripts over 2 MiB on this machine (9 exam sessions in `/tmp/exam-*`, 2 helper
transcripts and the lead of session c10f0e1d). The lead is live and still grows: it was frozen for the numbers below at
06:38:19 UTC (2,932 lines, 397 turns) as `scratchpad/be-snap/lead-snapshot.jsonl`.

## Results table (R = tokens re-read after the clear; H = 5k; `--scan --table`)
| transcript | MB | turns | model | $ | peak ctx | $/turn per 100k ctx | held-out err: a turn, the sum | best cut R=0k: ctx, $ saved (%) | best cut R=20k | best cut R=50k | N for 10 turns (R=20k) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| exam tcb1l1tz-hard | 2.1 | 52 | fable-5-2 | 6.42 | 67k | -0.6111 | 62%, 36% | 65k, -0.65 (-10%) | 62k, -0.70 (-11%) | 62k, -0.70 (-11%) | - |
| exam 7uc-us4s-long | 2.2 | 81 | haiku-5-5 | 0.10 | 67k | 0.0000 | 44%, 6% | 64k, -0.01 (-8%) | 64k, -0.01 (-9%) | 64k, -0.01 (-9%) | 9196k |
| helper c10f0e1d/acf9703ec5 | 2.2 | 117 | haiku-5-5 | 2.13 | 423k | 0.0062 | 19%, 1% | 309k, 0.64 (30%) | 304k, 0.54 (25%) | 309k, 0.37 (17%) | 127k |
| exam mj6orps1-long | 2.2 | 60 | fable-5-2 | 5.19 | 67k | -0.0492 | 88%, 11% | 62k, -0.52 (-10%) | 62k, -0.70 (-13%) | 62k, -0.70 (-13%) | - |
| exam uyrfmjcw-long | 2.3 | 56 | fable-5-2 | 5.70 | 68k | -0.3706 | 63%, 1% | 65k, -0.59 (-10%) | 62k, -0.70 (-12%) | 62k, -0.70 (-12%) | - |
| exam 89641x35-hard | 2.3 | 54 | haiku-5-5 | 0.08 | 66k | 0.0002 | 55%, 36% | 66k, -0.01 (-9%) | 63k, -0.01 (-11%) | 63k, -0.01 (-11%) | 1473k |
| exam n2ng7f6h-hard | 2.3 | 76 | haiku-5-5 | 0.10 | 67k | -0.0013 | 49%, 5% | 67k, -0.01 (-8%) | 65k, -0.01 (-9%) | 65k, -0.01 (-9%) | - |
| exam powwo5ri-long | 2.3 | 58 | fable-5-2 | 5.36 | 67k | -0.0443 | 86%, 43% | 67k, -0.55 (-10%) | 65k, -0.70 (-13%) | 65k, -0.70 (-13%) | - |
| exam r1d3bk6d-long | 2.3 | 66 | fable-5-2 | 6.03 | 67k | -0.5980 | 72%, 6% | 67k, -0.57 (-9%) | 66k, -0.70 (-12%) | 66k, -0.70 (-12%) | - |
| helper c10f0e1d/6761e5bbd6 | 2.4 | 180 | haiku-5-5 | 4.90 | 341k | 0.0131 | 86%, 1% | 248k, 2.39 (49%) | 262k, 2.01 (41%) | 254k, 1.53 (31%) | 99k |
| exam ar-zjo-w-hard | 2.5 | 85 | haiku-5-5 | 0.12 | 66k | -0.0034 | 38%, 14% | 59k, -0.01 (-7%) | 59k, -0.01 (-8%) | 59k, -0.01 (-8%) | - |
| exam 79pcbp19-hard | 3.8 | 98 | haiku-5-5 | 0.18 | 66k | -0.0024 | 64%, 8% | 48k, -0.01 (-5%) | 48k, -0.01 (-5%) | 48k, -0.01 (-5%) | - |
| lead c10f0e1d | 8.6 | 397 | fable-5-2 | 98.28 | 775k | 0.0384 | 84%, 4% | 160k, 12.86 (13%) | 650k, 11.91 (12%) | 650k, 11.19 (11%) | 556k |

The lead, frozen snapshot (`breakevenGHM.py scratchpad/be-snap/lead-snapshot.jsonl`), lead requests only (helpers are
their own rows):
| policy on the lead ($98.28, 397 turns) | R = 0 | R = 20k | R = 50k |
|---|---|---|---|
| clear every time the context reaches 200k | 7 cuts, -$22.04 (22%) | 8 cuts, -$17.04 (17%) | 11 cuts, -$3.30 (3%) |
| clear every time the context reaches 400k | 2 cuts, -$10.38 (11%) | 2 cuts, -$8.94 (9%) | 2 cuts, -$7.15 (7%) |
| clear every time the context reaches 600k | 1 cut, -$11.72 (12%) | 1 cut, -$10.86 (11%) | 1 cut, -$9.58 (10%) |
| one cut at the first turn at 200k (turn 17) | -$4.76 (5%) | -$3.40 (3%) | -$1.38 (1%) |
| turns to pay back a clear at 200k: fit / read price | 30.6 / 58.6 | 44.7 / 85.6 | 80.3 / 154.1 |
| N: past it a clear pays back within 10 turns (fit) | 452k | 556k | 711k |

## The rule, one line
**Turns to pay back a clear = (fresh start x cache-write price + handoff x output price) / (per-turn read of the context
now - per-turn read of the fresh start).** At list prices: on fable-5-2 with the 1-hour cache (write = 80x a read), past
200k tokens a clear pays back within 59 turns at R = 0, 86 at R = 20k, 154 at R = 50k (read price; the fitted curve says
31 / 45 / 80). On the two haiku-5-5 helpers with the 5-minute cache, at 200k it pays back within 2.3 / 2.6 / 21.4 to 21.5 turns
at R = 0 / 20k / 50k (read price; the fit says 1.2 to 2.6 / 1.6 to 3.4 / 8.2 to 17.3). The payback is short at R = 0 and
20k because haiku's price is 5x over 100,000 prompt tokens and a fresh start of 69k or 89k falls back under it; at
R = 50k the fresh start is 119k, still over the tier, so it pays only the slow way. Assumptions printed with it: H =
5,000 tokens, B = the session's first-turn context (72k lead, 64k helpers), the fresh start written cold (nothing warm
from before), the turns after the clear happen as they did.

## What is a result, what is a lead
- RESULT (computed from the files, one snapshot): the table above; the 9 exam sessions never pay for a clear (best cut
  -5% to -13% at every R): they stay under 68k and compact 2 to 6 times already.
- RESULT: the per-turn fit is poor (84% mean error a turn on the lead) but sound on sums (4% on the 99 held-out turns'
  total; 1% on both helpers): a rule over many turns can use it, a forecast of one turn cannot. The fitted slope on the
  lead (0.0384 $ a turn per 100k) is 1.9x fable's read price (0.020), because big contexts also write more; the replay
  removes only reads, so the read-price column is the conservative one.
- RESULT: a single cut saves little on the lead (best 13% at R = 0) because the context grows back; clearing every time
  it reaches 200k is the best policy here (22% at R = 0), close to ticket 31's estimate (-25%, 5 cuts, no compaction model).
- RESULT: the R sensitivity flips the answer on the lead: at R = 50k the 200k policy saves 3%, the 600k one 10%.
- LEAD: the haiku helpers (30% to 49% for one cut): two transcripts, both from one session.
- LEAD: every saving is counterfactual: whether the fresh session would have done the same work with the same output,
  and stayed right, is not measured. No real /clear is in these files.

## Weakest point
R. It decides whether to clear at 200k (17% saved at R = 20k) or barely at all (3% at R = 50k), and no number on this
machine pins it. The number that would: the context a fresh session adds between its first turn and its first edit,
after a real /clear with a handoff note, on the long task.

## Next decider
Run the long task twice by hand: once in one session, once cleared at 200k with a 5,000-token handoff (budget.fresh /
compact.seal); read R off the second transcript with this tool, and compare both bills and both answers. $0 here.

## Not verified
- Any real /clear: every saving above is a replay, not a run.
- That answers stay right after a clear.
- The tokens and turns a fresh session spends re-reading files (R stands in; its extra tool turns are not priced).
- A warm start: the fresh session is priced as writing all of S, though its system-prompt prefix may already be cached
  (ticket 31's sensitivity: -36% instead of -25% at 200k).
- The lead row of `--scan` moves while the session lives; the frozen-snapshot numbers are the ones quoted above.
- Server-side costs bill.py does not count (web search, web fetch).
- Selftest: 6 mutations made in a scratch copy outside the repo, each made it fail (strip writes before reads, fresh
  start at the 5-minute tier, a fall subtracted from the fresh context, the handoff free, the rule forgets R, the fit's
  slope halved). After the second reader, 12 more, each made it fail (see below). Not mutated: the table printer.

## Second reader
1. *The payback rule priced the fresh start and the handoff at Haiku's base rate* (wrong number). Reproduced: the
   fresh start of 119,155 tokens costs $0.0745 to write, and the payback at 200k, R = 50k, is 21.5 turns, not 4.3. Fixed:
   `payback_rule` now prices once(C) with bill.cost (handoff request with its read of C, fresh-start write, less the
   read of C the fresh first turn replaces), so tiers apply; N is solved as the smallest C with 10 b (C - S) >= once(C).
   On fable (one flat price) the handoff's read of C and the replaced read cancel, so every lead number is unchanged;
   the Haiku line, the helpers' N (127k, 99k) and the two Haiku exam N (9196k, 1473k) are the new ones above.
2. *The selftest did not check the payback columns, the write tier, or lead/helper filtering* (weak test). Reproduced:
   `turns_at_read` doubled still gave BREAKEVEN OK. Fixed: the selftest now checks both payback columns against
   once / ((200k - S) r); two Haiku 5.5 cases (fresh start 125k over the tier, 35k under it) for once, the read-price
   payback and N; a second built transcript with 5-minute writes, two sidechain lines, one unpriced request and one 50%
   drop (tier, 12 own requests, 1 unpriced, 1 drop, peak); the fit held to its training turns with held-out turns
   lifted $1 (slope, intercept, error 1, sum error); best_ctx the context of the best turn. Each mutation the reader
   listed now fails it: turns_at_read doubled, turns_at doubled, write tier always 1h, sidechain kept, training on every
   turn, best_ctx from the next turn, drop threshold 70%, sum_share 0, unpriced kept; and three more: handoff at the
   base tier, fresh write at the base tier, handoff free.
