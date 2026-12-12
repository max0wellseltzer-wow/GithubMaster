# A6 prompt batch — exact instructions for Max (prepared by Claude Code 2026-10-05)

Why you, not Claude: the shared rule says "prompts/ is never edited by Claude."
Trigger: DECISION. Evidence: 15stepsforautomatedtradetesting.txt + the protocol-15-coverage.md
audit (items 1, 7, 8, 9, 11, 13, 14) + Cowork's 2026-10-05 base-rate study.

## The D33 batching rule, first
PROMPTS_CHANGELOG allows AT MOST ONE change per project per week. tv-tests (1.0->1.1) and
tv-guard (1.1->1.2) already changed TODAY (2026-10-05, the freeze-day batches). Two readings:
 (a) strict: apply tv-lab and tv-ledger now; tv-tests and tv-guard on/after 2026-10-12;
 (b) freeze-day consolidation: all of today counts as assembling v1 before any of these
     builds starts; apply all four now (Claude Code's recommendation - D33's purpose is "never
     mid-step", and none of these projects has started its build).
DECIDED by Max 2026-10-05 (in-session): reading (b) - apply all four now; write
"reading (b), freeze-day consolidation" in each changelog row's evidence cell.

## 1. tv-tests/prompts/BUILD.md   (version 1.1 -> 1.2)
In <components>, EDIT the Test Card bullet: after "required number of decision TIMES (from a
power simulation that includes correlation between assets decided together)" insert:
", and a minimum trade count (default 100) - the card requires whichever of the two is larger"
In the same <components> list, EDIT the Metrics bullet: change
  "95% interval on expectancy from a bootstrap resampling whole trading days"
to
  "95% interval on expectancy from a bootstrap resampling whole trading days (10,000 resamples)"
and after "deflated Sharpe ratio using the Tries Log count" insert
  "; probability of backtest overfitting and minimum track record length (Bailey & Lopez de
  Prado), both from the same Tries Log count"
In <components>, EDIT the Point-in-time bullet: after "never today's list" insert:
  "; a delisted asset closes at its last traded price and STAYS in the results"
In <components>, EDIT the No repeats bullet (or add beside it):
  "- One venue per card: a card whose assets mix exchange prefixes is refused (fees, sessions
  and data quality differ per venue; a mixed card averages them into fiction)."
In <components>, EDIT the Regime check bullet: change "as defined in config before data is seen"
to "as defined in config before data is seen (defaults: trending = daily ADX(14) > 25, choppy =
daily ADX(14) < 20; a CONFIRM pass needs >= 20% of trades in each)"

## 2. tv-lab/prompts/BUILD.md   (version 1.0 -> 1.1)
In <design>, after the "Comparisons are PAIRED" bullet, ADD:
"- Max-versus-Claude comparisons are BLIND by construction (commit-then-reveal): each party's
  call is appended to tv-ledger first as a COMMIT entry holding only sha256(plaintext call);
  the plaintext DECISION follows only after both commits exist. A call whose plaintext lands
  after the next bar opens counts as SKIP (recorded, scored as no-position). The first 20
  opportunities also record the seconds from bar close to each party's commit (latency log)."

## 3. tv-ledger/prompts/BUILD.md   (version 1.0 -> 1.1)
In <step_3_schema>, after "machine-checkable claims," insert:
  "an optional commit_sha256 linking a DECISION to its earlier COMMIT entry,"
In <step_6_behaviour>, ADD a check:
"(e) commit-then-reveal: a DECISION carrying commit_sha256 must match an earlier COMMIT entry
  by that actor (sha256 of the plaintext equals the committed hash, commit time before the
  decision's bar closed); a mismatch, a missing commit, or a reveal after the next bar's open
  is FAIL (the reveal-late case is scored SKIP by tv-lab, but the ledger still records FAIL
  so late calls are never silently dropped)."

## 4. tv-guard/prompts/BUILD.md   (version 1.2 -> 1.3)
In <components> item 14 (claim tracker), ADD after the existing text:
"14b. Verdict-sampling audit: after every indicator onboarding run, 30 screener verdicts are
  drawn at random and shown to the user to compare against the TradingView chart; each becomes
  a MATCH or ERROR row in the claim tracker. Unsupervised trust in a signal path is a flag the
  health page shows only after 300 consecutive MATCH rows for it; any ERROR resets the streak
  and files an erratum in the project that produced the verdict."

## Apply procedure (per changed file)
1. Edit the prompt text as above; bump the version in line 1's `<!-- prompt_version: X.Y -->`.
2. Open ..\PROMPTS_CHANGELOG.md and append a row:
   | <project> | <new version> | TBD | DECISION | 15stepsforautomatedtradetesting.txt + protocol-15-coverage.md + Cowork base-rate study 2026-10-05; batching reading (a) or (b) | <one-line summary> |
3. Run: python -m tv_core.promptkit lint
   It prints the sha12 it expects for the changed prompt. Replace TBD with that value.
4. Run the lint again: it must print PROMPT LINT CLEAN.
5. Run: check_all.bat  (must end CHECK_ALL PASSED)
6. Run: state_packet.bat
Claude Code will re-verify the batch at its next session start (it reads the changelog).

## P1 ADDENDUM (Max approved 2026-10-05 "all the P picks"; your hand per the prompts rule)
File: tv-tests/prompts/BUILD.md  (version 1.2 -> 1.3)
EDIT the Metrics bullet: after "deflated Sharpe ratio using the Tries Log count" (and the
PBO/MinTRL text you added in A6), insert:
  "; probabilistic Sharpe ratio (PSR) reported beside it, so skew and excess kurtosis
  cannot flatter a result"
EDIT the Test Card bullet: after the minimum-trades clause from A6, insert:
  ", and a capacity statement: the order size at which the strategy's own market impact
  erases the edge, stated before lock"
Changelog row: | tv-tests | 1.3 | <sha12 from lint> | DECISION | Max P1 2026-10-05 +
AI_TRADING_FAILURE_MODES.md (LdP #3, MARKET FIRE G3); D33 note: same-day consolidation
reading (b) if applied today, else next weekly window | PSR beside DSR; capacity per card |
Then: python -m tv_core.promptkit lint (take sha12) -> lint clean -> check_all.bat -> state_packet.bat
