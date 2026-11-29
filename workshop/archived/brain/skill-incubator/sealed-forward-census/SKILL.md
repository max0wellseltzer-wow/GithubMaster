---
name: sealed-forward-census
description: Classify every bar a sealed or pre-registered forward test could count - PRE_SEAL, OPENED_BEFORE_SEAL (partly seen at sealing, hours printed), FORMING, ENDS_AFTER_CUTOFF, NO_RETURN, LAST_NO_NEXT_OPEN with its PHANTOM_COST_ONLY sub-flag, or COMPLETE - decode the END cutoff epoch against the date the sealed text states (END_LABEL), recompute the sealed statistic as named (one-sided Student t with n-1 df next to the normal-z p, T_VS_Z_FLIP when a p value computed with z instead of t flips the verdict at alpha), and print the corrected n, Sharpe, p and verdict over the sealed window's first N counted bars (NOT_DUE before then, as wild/score.py's r[:52]; a window it cannot apply is a status, never PASS/FAIL), whether "made before any forward data exists" is true, and whether the scorer's keep rule (t > last_bar, open < cutoff; and the current one with open >= sealed_utc) admits a non-COMPLETE bar. Use whenever a sealed or pre-registered forward test is sealed, amended, scored or re-scored - before writing "made before any forward data exists", before counting forward weeks toward a sealed n, when checking the cutoff epoch of a pre-registered test before scoring, when a forward test's p value uses z instead of t, and before appending any score to a hypotheses chain (on 2026-11-07 H-TREND-1R's scores counted each of its 287 markets' phantom cost-only last week, used a normal z for its sealed t and a cutoff a year early, and H-TREND-1's "before any forward data" sentence was written 55 hours into its first forward week). It never appends anything itself. Pairs with pre-register, forward-seal-reverify, hac-forward, fork-audit, chain-supersession-view and epoch-literal-dater.
---

# sealed-forward-census

A sealed test is only as honest as the list of bars it ends up counting. On 2026-11-07 that list was wrong four ways in
one afternoon, and every one was found by a reviewer, not by the scorer:

- **Phantom last week** (PR #110 review finding 13, `wild/score.py:49`). Returns are open-to-open and the loader drops
  the forming bar, so each market's last closed bar has no next open; the backtest gave it a price move of 0 and kept
  the cost. XBTUSD's last "return" was -2.65e-07 = 0.001 x |0.08741427 - 0.08767976|. `keep = t > seal` counted it, so
  every forward n was one too high.
- **z for a sealed t** (finding 14, `wild/score.py:72`). The sealed text says one-sided t-test; the code used a normal z.
  At n = 52 and t = 1.66 that is p 0.0485 (PASS) against the sealed t(51) p 0.0515 (FAIL).
- **Seal inside the first forward week** (finding 22; chain seq 7 corrects seq 1). `last_bar_utc_before_seal` was
  2026-10-29, sealing was 2026-11-07 07:19 UTC, so the first forward bar had opened 55 h earlier and sat in the cache.
  Note the structure: if the last closed bar is the seal's anchor, the next bar has ALWAYS already opened unless the
  seal lands exactly on a bar boundary. "Made before any forward data exists" is false by construction.
- **Cutoff a year early** (chain seq 4 and 5, corrected by seq 6). H-TREND-1R kept weeks with open < 1762473600,
  commented as 2026-11-07; it is 2025-11-07, so every week after 2025-11-07 was dropped: 33 weeks of available data,
  since Binance's 1w files end 2026-06-29 (seq 4 and 5 scored 347 weeks, seq 6 scored 380). The fix,
  `wild/runs/2026-11-07/htrend1r_cutoff_fix.py`, re-implemented the keep rule by hand (open + 7 d <= 1794009600, last
  bar per market dropped). This tool is that rule, written once and tested.

## How

Each bar gets flags; a bar with none is COMPLETE. A bar the scorer counted that is not COMPLETE is a defect, never a
judgment call. By default (the scorer's loader dropped the forming bar, as wild/score.py's does) LAST_NO_NEXT_OPEN
goes on each market's last CLOSED bar (open + bar <= data_asof_utc), whatever its net_ret holds: a pre-fix scorer's phantom return there is a defect, and a fixed scorer's blank there (`r[-1] = np.nan`
in wild/score.py and htrend1r_cutoff_fix.py) leaves it NO_RETURN and uncounted, so the real week before it stays
COMPLETE. When the scorer's loader KEPT the forming bar (ccxt `fetch_ohlcv` does by default), say so with
`--loader-keeps-forming` (body `loader_keeps_forming: true`): the last closed bar's next open is then in the data, its
open-to-open return is real, and the flag goes on the market's last row present instead. When the END literal decodes to a date other than the one the sealed text states, bars are classified
against the stated date (the sealed words are the authority) while the scorer's keep rule is shown with the literal it
used, so the bars it wrongly dropped are counted too.

## The tool (ships with this skill): `sealed_forward_census.py`, pure stdlib, selftest 32/32

```
python sealed_forward_census.py BODY.json BARS.csv [--json] [--end EPOCH --end-label YYYY-MM-DD]
       [--asof EPOCH|ISO] [--bar-seconds 604800] [--convention open-to-open|close-to-close] [--cost 0.001] [--alpha 0.05]
       [--loader-keeps-forming]
python sealed_forward_census.py --selftest
```

- BODY.json: the hypothesis body or a chain entry. Reads `sealed_utc`, `last_bar_utc_before_seal` (any epoch unit,
  decoded like the bars' opens), `end_utc`/`cutoff` with `end_label`, `bar_seconds`, `convention` (only
  open-to-open/o2o/close-to-close/c2c, any case, spaces or underscores for hyphens; anything else exits 2, since a
  misread convention would silently skip LAST_NO_NEXT_OPEN), the sealed window (`window_bars`, else from the test's
  own text: "over the 52 weeks after ...", "the sealed 52-week test", "the next 52 weekly bars"; weeks/days/hours only
  when that unit is the bar). With a window the verdict is the test over the first N counted bars, as wild/score.py's
  `r[:52]`, and fewer than N is `NOT_DUE (k bars to go of N)`; a window named only elsewhere in the body (H-TREND-1's
  statement says "the NEXT 52 weekly bars") gives `WINDOW_UNAPPLIED`, two different ones `WINDOW_AMBIGUOUS`, in place
  of PASS/FAIL. A non-finite return, mean, sd or p gives verdict `UNDECIDABLE` (NONFINITE_RETURN), never PASS/FAIL
  from a NaN compare. The test's name from
  `test`/`score` (word-bounded: "t-test"/"Student" -> t, "z-test"/"normal approximation"/"normal distribution" -> z,
  so "the first test" and "normal market conditions" name nothing; both at once -> verdict TEST_AMBIGUOUS; alpha from a
  standalone "p < 0.05" if not given), `loader_keeps_forming`, `cost`/`cost_per_side`, the time the sentence below was
  written (`claim_utc`, else `made_utc` as the chain's amendments write it, else `written_utc`, else `sealed_utc`),
  `data_asof_utc` (when the scorer's data was fetched; or `--asof`), and any sentence saying "before / prior to / ahead of (any / the) forward data / bar(s)" or "no forward
  data / bar(s)". Text inside quotes ('...', "...", curly quotes) is skipped as reported speech: chain seq 7 quotes
  seq 1's sentence to retract it, and seq 7 merged with seq 0 exits 0. Each field is read on its own (a sentence never
  runs into the next field). An unquoted sentence is the body's assertion only when neither a negation (not, never,
  false, wrong(ly), incorrect(ly), n't) nor a reporting verb (say(s)/said, claim(s/ed), wrote/write(s)/written,
  state(s/d), assert(s/ed), quote(s/d), read(s)) precedes it in its sentence, the NEXT sentence holds no negation
  ("seq 1 said it was made before any forward data exists. That was not so." is a retraction), and the body has no
  `corrects`/`corrects_seq`; an asserted false sentence exits 1. A false sentence that is only mentioned (negated,
  or inside a correction) is NO_FORWARD_MENTION_UNASSESSED, exit 2: asserting and retracting read alike there. If an
  asserted sentence's body lacks `last_bar_utc_before_seal` or any time for it (chain seq 1 read alone), the status
  NO_FORWARD_CLAIM_UNVERIFIABLE and exit 2. Merge the sealed entry's fields into an amendment's body before checking
  it. Other wordings are not recognised as the claim.
- BARS.csv: `open_utc` plus optional `market`, `position`, `net_ret`, `counted` (what the scorer actually
  counted: 1/0, 1.0/0.0, true/false, yes/no in any case; any other value, blank included, exits 2; without the column
  what the scorer counted is UNKNOWN: the census shows what the pre-fix keep rule (t > last_bar, open < cutoff, the
  widest any known scorer version used) and the current wild/score.py rule (also open >= sealed_utc) would admit, and
  a non-COMPLETE bar the pre-fix rule admits is COUNTED_UNKNOWN, exit 2, never 1: a fixed scorer's export must not be
  blamed for a week it dropped. Only a `counted` column proves a counted defect. **Input contract:** one row per bar the scorer's loader
  returned, blank `net_ret` rows included (a loader gap, or the last closed bar a fixed scorer blanked itself). A
  forming bar's row may be there either way; whether the scorer saw it is `--loader-keeps-forming`. Do not drop blank rows: a series that silently omits the blanked last bar makes the real week before it
  look like the last one.
- Give `--asof` (or `data_asof_utc`) on every open-to-open run. Without it (and without `--loader-keeps-forming`) a trailing blank `net_ret` is either a
  forming bar the loader dropped or a last bar the scorer already blanked, and the tool cannot tell which; it exits 2
  with that message rather than move LAST_NO_NEXT_OPEN onto a real week (a false exit 1) or off a phantom (a false 0).
- Exit 1 when a bar the `counted` column marks is not COMPLETE, END's date disagrees with its stated date, or the
  body asserts a false "no forward data" sentence; 2 on bad input (an unknown convention or `counted` value, a JSON
  list/object/boolean where a number belongs, a body that is not an object, unreadable JSON or CSV; any internal error
  is caught and exits 2, so a traceback can never read as exit 1's "defect proven"), an ambiguous tail, a FORMING row
  (open + bar > as-of) that carries a net_ret while the loader is said to drop the forming bar (that loader cannot have
  scored it: pass `--loader-keeps-forming` or fix `--asof`), COUNTED_UNKNOWN, or an unverifiable or unassessed "no
  forward data" sentence (when nothing proves a defect). An END literal that decodes to the day before its stated date
  is a MISMATCH even when it is 1 s short (1794009599 for 2026-11-07): it moves the boundary week, and a note says how
  many seconds short it is. The first forward bar is taken as last_bar + bar_seconds or the earliest later CSV row, whichever is
  earlier, so a CSV gap cannot make the sentence look true. When END's literal is in a different unit from the bars'
  opens (ms against s), a note says so: a scorer comparing them raw kept or dropped everything.
- The selftest replays the real XBTUSD weekly tail from `wild/cache` and the real chain values: the 2026-11-05 bar
  seen 55.3 h at sealing and FORMING; the phantom -2.6548e-07 week; the review's replay where pre-fix counting gives
  n = 3 for 2 real weeks and exits 1 while the fixed counting exits 0, both as a `counted` column and as the fixed
  scorer's own NaN-tail export (2026-10-22 COMPLETE, n 2, exit 0; exit 2 without `--asof`); a counted blank bar
  flagged NO_RETURN alone; 1762473600 decoding to 2025-11-07; END 1794009600 keeping exactly the cutoff-fix script's
  weeks (last kept 2026-06-22, as seq 6 records); a close-to-close week FORMING past the as-of time; p_t 0.0515 vs
  p_z 0.0485; the shared decoder in use with no bytecode left in its folder (that check prints SKIP, uncounted,
  when `epoch-literal-dater` is not beside this skill). Four later checks: a millisecond
  `last_bar_utc_before_seal` classifying exactly like seconds (55.3 h, sentence FALSE, exit 1); a loader that kept the
  forming bar (2026-10-29 COMPLETE, n 3, exit 0 with `--loader-keeps-forming`, 1 without); "first test"/"last test" not
  read as a t-test and t+normal reported TEST_AMBIGUOUS; the selftest's temporary folder removed. Four more from a
  second review: `counted` written 1.0, TRUE or Yes exits 1 like 1 on the pre-fix phantom count, and "2" or blank exits
  2; chain seq 1's body alone gives NO_FORWARD_CLAIM_UNVERIFIABLE, exit 2; `made_utc` dates the sentence (a seal on
  the 2026-11-05 boundary, written 2026-11-07 07:36, is FALSE at 55.6 h); "step < 0.5" sets no alpha, "normal market
  conditions" names no z-test, and "prior to any forward data" is read as the claim. Six from a third review: chain seq 7 merged with seq 0 exits 0
  (the claim only quoted), an unquoted mention in a correction or a negated one is NO_FORWARD_MENTION_UNASSESSED, exit
  2; the phantom export without `counted` exits 2 COUNTED_UNKNOWN (with it, 1); a fixed 52-week two-market export
  without `counted` exits 2, not 1, and with its true `counted` exits 0 at n 52; convention "o2o" exits 1 on the
  counted phantom like "open-to-open" and "next-open to next-open" exits 2; a CSV missing the 2026-11-05 week still
  dates the first forward open 2026-11-05 (sentence FALSE); an ms END against second opens is noted. Six from a fourth
  review: 60 counted weeks under "over the 52 weeks after ..." are tested on the first 52 (FAIL, the p_t of `r[:52]`)
  though all 60 would PASS, 10 weeks are NOT_DUE (42 to go), and a window named only in the statement is
  WINDOW_UNAPPLIED; unquoted reported speech ("seq 1 said ... That was not so.", "Seq 1 claimed: ... Wrong;", a bare
  "seq 1 said ...", and a correction entry's plain mention) exits 2, while another field's "Not reviewed yet." leaves a
  real assertion at exit 1; alpha [0.05], cost {"x": 1}, a list body, bar_seconds "weekly", alpha true, 200k-deep JSON
  and last_bar 1e400 all exit 2; a counted net_ret of inf is UNDECIDABLE; a FORMING row with a net_ret in default mode
  exits 2 (0 with `--loader-keeps-forming`); END 1794009599 is a MISMATCH with the "1 s before" note. Each of eleven
  mutations (removing NO_RETURN, PHANTOM, ENDS_AFTER_CUTOFF, FORMING or OPENED_BEFORE_SEAL; placing LAST_NO_NEXT_OPEN on
  the last return-bearing bar; dropping the ambiguity refusal; t -> z; always-matching END_LABEL; the local decoder;
  writing bytecode) fails at least one check, as does each of seven more: no quote skipping, no correction rule, no
  negation rule, COUNTED_UNKNOWN treated as proof, the old free-text convention, the old first-forward-open, no unit
  note; and each of eleven from the fourth review: no window, no NOT_DUE, no statement-window status, no reporting-verb
  rule, no next-sentence negation, fields joined into one text, no catch-all, no type check on numbers, no finite
  mean/sd check, no forming-row contradiction, no 1 s note. (Narrowing the first `except` list alone changes only the
  message, since the catch-all still exits 2.)

## What it does NOT do

- It appends nothing. A corrected score goes on the chain as a new entry by the coordinator (CLAUDE.md limit 5).
- It does not verify the seal's hash or text (`forward-seal-reverify`), or which amendment is current
  (`chain-supersession-view`); it takes the body it is given.
- It does not fetch data or recompute positions: the per-bar returns are the scorer's. PHANTOM_COST_ONLY is an exact
  test (1e-12) and needs a held position; a real bar whose price did not move at all would also match, which is
  astronomically rare on real markets.
- Without a `counted` column it cannot say what the scorer counted, so it never exits 1 for counting then; it exits
  2 (COUNTED_UNKNOWN) when the pre-fix keep rule would admit a non-COMPLETE bar, and 0 only when no known keep rule
  would. Export `counted` from the scorer for a verdict.
- The "no forward data" reader is lexical. Quoted text is skipped, so a body that asserts the claim only by quoting
  it is missed (reported speech is the far commoner case); a stray opening apostrophe paired with a later closing one
  could hide text between them. Negation is a word list over the sentence before the match; a double negation
  ("it is not true that no forward data existed") reads as a mention and exits 2, never 1. So does any sentence with a
  reporting verb before it, even the body's own ("this entry states it was made before any forward data exists"), and
  any sentence followed by one holding a negation: those exit 2, never 1, so a real assertion worded that way is not
  proven. Wordings outside the listed phrases ("before forward prices were seen") are not recognised.
- The sealed window is read lexically from the test's text or `window_bars`. A window worded otherwise ("a year of
  weekly bars", "until 2027-11-05") is not recognised: the verdict is then over every counted bar and the report says
  so ("no window named in the test's text: every counted bar"); give `window_bars` for such a seal. A window in
  weeks/days/hours is applied only when that unit is the bar (52 weeks of daily bars is WINDOW_UNAPPLIED, not 364
  bars). It takes the first N counted bars in time order, as wild/score.py does; it does not check that they are
  consecutive weeks.
- Without `--asof`, nothing is flagged FORMING, so a close-to-close bar that closed after the data was fetched is
  not caught. It cannot detect a CSV that broke the input contract by omitting blank rows.
- It cannot always tell from the CSV whether the scorer's loader kept the forming bar: it assumes dropped (wild's
  loader) and flags the last closed bar. When a FORMING row carries a net_ret the contradiction is caught (exit 2). When
  that row is blank (a fixed scorer that kept the forming bar and blanked it itself), nothing contradicts the
  assumption: pass `--loader-keeps-forming`, or that real week is a false LAST_NO_NEXT_OPEN (exit 1).
- No HAC or autocorrelation correction (`hac-forward`), and no multiple-testing deflation: it reproduces the test the
  seal names, nothing kinder or harsher.
- Epochs are decoded with `epoch-literal-dater`'s `decode()` (imported without writing bytecode; checked against the
  local s/ms/us/ns magnitude rule on four known literals). The local rule is used for what `decode()` declines
  (non-integers, instants outside 2000-2100) or if the sibling is missing or disagrees; `--json` names the decoder in
  `settings.decoder`.
