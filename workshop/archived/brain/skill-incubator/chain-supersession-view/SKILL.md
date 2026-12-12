---
name: chain-supersession-view
description: Show which entry of an append-only *.chain.jsonl is CURRENT once corrections have been appended - it verifies the chain first (each hash, each prev link, sealed segments, cross-checked against tv_core.chain.read_verified), groups entries by subject (kind plus hypothesis, amends, statement ID or template+params; a weekly forward score holding forward_weeks is its own subject), follows corrects_seq (int, list or stringified) to print each subject's CURRENT seq and its superseded trail, tells a whole supersession from a correction of some fields, flags FORKED_CURRENT (two CURRENT entries for one subject, e.g. an unlinked re-score; two weekly forward scores of different forward_weeks are points of a series, not a fork, even when a correction of the earlier week is appended later; two unlinked contradicting scores of the SAME week are a fork, whether that week is the latest or an earlier one), STALE_TARGET (a correction aimed at a seq that was already superseded, skipping its successor), TEXT_ONLY_CORRECTION (prose 'corrects' with no seq, and the seq it most likely means), PROSE_DISAGREES (the prose names a same-subject seq no link covers), UNFILLED_DRAFT, DUPLICATE_UNLINKED (keyed subjects only), DANGLING, CORRECTION_CYCLE and BROKEN at seq, and with --draft SEQ prints a correction body shaped like the line's CURRENT entry, naming every CURRENT entry that supersedes SEQ or corrects some of its fields, every unlinked FORKED_CURRENT rival of it and every unlinked duplicate copy of it (the original too), every value a placeholder, to append through tv_core. Read-only, never writes. Use whenever you are about to quote "the" score, verdict, seal or plan from a chain that has had corrections appended, and before you append a new correction (on 2026-11-07 the H-TREND-1R score was written three times - seq 4, its correction seq 5, and seq 6 after a cutoff labelled 2026-11-07 turned out to be 2025-11-07 - and only seq 6 may be quoted). Pairs with chain-query, chain-tail-link-check, writer-seq-fork-scan, sealed-forward-census and figure-claim-audit (its sweep reports NEEDS_NEW_ENTRY; this drafts the entry).
---

# chain-supersession-view

**Why.** An append-only chain is never edited, so a corrected figure lives on beside its correction (Limit 5). Whoever
reads the chain later must find the CURRENT entry, and grep finds the first one. On 2026-11-07
`wild/runs/2026-11-07/hypotheses.chain.jsonl` came to hold, for one hypothesis:

- seq 4: the H-TREND-1R score, Sharpe 0.488, p 0.1035, 347 weeks;
- seq 5: its correction, linked by `corrects_seq: 4` (the phantom cost-only last week, review finding 13; a normal z
  instead of the sealed Student t, finding 14);
- seq 6: `corrects_seq: [4, 5]`, Sharpe 0.460, p 0.1072, 380 weeks. Its `why` records that seq 4 and 5 kept weeks
  before cutoff 1762473600, which is 2025-11-07, not the 2026-11-07 their code comment said
  (`wild/runs/2026-11-07/htrend1r_cutoff_fix.py`, commit 4fc8cd79).

The same chain also holds two partial corrections of the first amendment (seq 1). Seq 3 corrects its power figures in
prose only ("the power figures of the first amendment", no `corrects_seq`). Seq 7 corrects its wording ("made before any
forward data exists", finding 22). Seq 1 stays the record for its calibration and its SPRT. Separately,
`forward_plans.chain.jsonl` holds the survivor plan twice, with no link between the two entries (ledger part 2: "sealed
twice ... noted, not removed"). Each of these is easy to misquote.

## How

1. Verify exactly as `tv_core.chain` does: seq in order, prev = the previous hash, hash = sha256 of the canonical JSON
   (sort_keys, separators `(',', ':')`, ensure_ascii=False) of the entry without `hash`, and sealed segments first. Then
   compare the count and head with `read_verified` when tv_core imports. Only the verified prefix is analysed. A
   BROKEN chain is reported with what precedes the break, and nothing at or after the break is quoted.
2. Subject = kind + the first of `hypothesis`, `amends`, the ID opening `statement` (`H-TREND-1R: ...`), and
   `template`+`params`. A keyed entry that holds a series field (`forward_weeks`, `week`) gets its own subject,
   `score | H-TREND-1R | series forward_weeks`: `wild/score.py` scores every hypothesis on the chain, H-TREND-1R
   included, and its weekly forward score is another measurement than seq 6's one-off book score. A correction may
   still link across the two (same kind and key). `--key a,b` replaces this rule, and `--key kind` groups by kind
   alone.
3. Links come from `corrects_seq` (an int, a list of ints or digit strings, or either stringified). A correction that restates at least half of its target's content fields supersedes
   the target whole. Otherwise it corrects only the fields it shares with the target, or the fields that contain a
   phrase it quotes, and the target stays CURRENT for the rest. Of two unlinked CURRENT entries of a keyed subject
   whose `forward_weeks` or `week` differs (`--series a,b` replaces these; digit strings compare as numbers, so `'10'`
   follows `'9'`), the one with the lower value is an earlier point of a series, whichever seq is later:
   `wild/score.py` `record()` appends one `score` per forward week with no `corrects_seq`, by design, and a linked
   correction of week 2 appended after week 3 is still the week-2 point. The earlier point leaves CURRENT, the latest
   is the one to quote, and nothing is flagged. A linked correction of a series point that does not restate the series
   field (it gives only `sharpe_annual` and `p_one_sided`) inherits its targets' series subject and value, so it stays
   that week's point: the series does not fall back to an older week, and the plain subject (the book score) keeps its
   one CURRENT entry.
4. Flags: FORKED_CURRENT (one keyed subject has two CURRENT entries, neither linked to the other nor a later point of
   a series, and the later restates at least half of the earlier's content or holds a decisive field - a name with
   the part verdict, p, pvalue, sharpe, result, decision or test - with another value: no single entry can be quoted.
   Two unlinked entries with the SAME series value are compared by the same rule even when a later week has already
   made both earlier points: week 3 re-scored after week 4 with another Sharpe is FORKED_CURRENT for the
   `forward_weeks=3` point, and the report marks both earlier-point lines FORKED), STALE_TARGET (a correction names a
   seq that earlier entries had already superseded whole and names none of them, so it forks the line),
   TEXT_ONLY_CORRECTION (guessed from 'chain seq N', then 'the first <kind>', then the latest same-subject entry that
   shares a field), PROSE_DISAGREES (the `corrects` or `kind_of_entry` prose names an earlier seq of the SAME subject
   that `corrects_seq` neither names nor reaches through its targets' own supersessions; a seq named as context - "seq
   0's universe", "the hypothesis at seq 2", or a missing or later seq - is not flagged, because the link decides),
   UNFILLED_DRAFT (an appended entry still holds a `--draft` placeholder),
   DUPLICATE_UNLINKED, DANGLING (missing seq, later seq, or another subject), CORRECTION_CYCLE, BROKEN at seq, TORN,
   VERIFIER_DISAGREES. DUPLICATE_UNLINKED and FORKED_CURRENT apply only to a keyed subject. When the subject is the
   kind alone (a bus EVENT, an anchor, a heartbeat), identical repeats are routine. They are listed as repeats and not
   flagged, so `shared/anchors` (seqs 6 and 9) and `shared/bus` (seq 279) exit 0. A duplicate line names the entry
   to quote in its place: the first copy if it is CURRENT, else the CURRENT entry that superseded it (or the latest
   point of its series), never a superseded seq, and says "FORKED: no single entry to quote" when that entry is
   FORKED. An earlier-point line names the CURRENT latest point, never another earlier point. A BROKEN chain prints
   the status line `BROKEN: n of m entries verified` and the flag `BROKEN at seq N` once. A directory or an unreadable
   file is `UNREADABLE` with the reason, exit 2.

## The tool (ships with this skill): `chain_supersession_view.py`, pure stdlib, selftest 47/47

```
python chain_supersession_view.py wild/runs/2026-11-07/hypotheses.chain.jsonl [more chains] [--key FIELDS] [--series FIELDS] [--json]
python chain_supersession_view.py CHAIN --draft 6     # a correction body for seq 6 (placeholders); you append it via tv_core
python chain_supersession_view.py --selftest
```

Exit 0 clean, 1 flags, 2 BROKEN / TORN / unreadable / verifiers disagree. The selftest replays the real entries (every
field verbatim, universes cut to 3 markets). Score CURRENT = 6 superseding 5 and 4. Seq 3 is a text-only correction
of seq 1's `power`. Seq 7 corrects seq 1's `why`. The forward plan is duplicated. One flipped byte in seq 5 gives
BROKEN at 5. `--draft 4` gives `corrects_seq: [4, 6]` and takes seq 6's field names (`p_one_sided_t`, no `run`).
Every value is a `<...>` placeholder, and none of seq 4's 0.488, 347 or 0.1035 appears. Appended unedited, it is
UNFILLED_DRAFT. Filled in, it is the single CURRENT score, superseding 6, 5 and 4, with no new flag. A correction of
an already-superseded seq (seq 3 corrects [1, 2], then seq 4 corrects 1 only) gives STALE_TARGET and FORKED_CURRENT,
exit 1. An unlinked re-score with a new Sharpe gives FORKED_CURRENT against seq 6, and so does a short one that
shares only 3 of seq 6's 10 content fields (`book_sharpe_annual`, `p_one_sided_t`, `verdict`) but flips the verdict
to PASS. Three weekly H-TREND-1 scores in `wild/score.py`'s shape (forward_weeks 2, 3, 4) give CURRENT 10, earlier
points 8 and 9, and no new flag; the same forward week scored twice with another Sharpe gives FORKED_CURRENT. A linked
correction of week 2 (seq 10, `corrects_seq: 8`) appended after week 3 (seq 9) gives CURRENT 9 and seq 10 as an
earlier point, no flag. forward_weeks `'9'` then `'10'` give CURRENT at week 10, no flag. A weekly forward score of
H-TREND-1R sits in its own subject, so `score | H-TREND-1R` keeps the one CURRENT seq 6. `--draft 1` on the real
line gives `corrects_seq: [1, 3, 7]` (seq 3 corrected seq 1's `power`, seq 7 its `why`), restates seq 3's
`what_decides_instead` and seq 7's `statement`, and its reference block holds seq 3's power, not seq 1's corrected
"292 weeks ... about 22-50%", and no timestamp; filled in and appended, it is the one CURRENT amendment, superseding
1, 3 and 7, with no new flag. `corrects_seq: ["4", "5", "6"]` links like
`[4, 5, 6]`. Week 3 re-scored after week 4 (unlinked, Sharpe 0.2 -> 0.9, p 0.2 -> 0.01, PASS) gives
FORKED_CURRENT at 11 against 9 with CURRENT still 10, and every earlier-point line names seq 10; week 2 re-scored after
week 3 gives FORKED_CURRENT at 10 against 8. `--draft 9` there gives `corrects_seq: [9, 11]`, and filled in and
appended it leaves CURRENT 10 and no new flag. The forward plan's duplicate, after seq 2 corrects seq 0, says quote
CURRENT seq 2, not seq 0. A flipped byte prints BROKEN once. A correction of seq 1 whose prose names another subject's seq
0 as context ("seq 0's universe"), and one of seq 6 naming "the hypothesis at seq 2", give no PROSE_DISAGREES; a
correction naming [1] whose prose also names an unlinked same-subject seq 0 still does. `--draft 1` (and `--draft 0`)
on the duplicated forward plan gives `corrects_seq: [0, 1]`; filled in from its reference values and appended, it is
CURRENT 2 superseding 0 and 1, with no fork. A correction naming the copy alone forks with seq 0, and the duplicate
line says FORKED instead of "quote seq 0". A whole correction of H-TREND-1R's week 3 that drops `forward_weeks` stays
the week-3 point (series CURRENT 10, week 2 an earlier point, the book score keeps CURRENT 6) and `--draft 9` there
restates `forward_weeks`; a field correction of week 3 joins the week-3 point (CURRENT 9 and 10). A directory is
UNREADABLE "a directory", exit 2. Identical ANCHOR, EVENT and tick bodies give no flag and exit 0. A read-only run on the real files
matches read_verified (8 and 2 entries, same head), gives exactly the expected flags, and leaves their bytes and mtime
unchanged; where the real chains or tv_core are absent those two checks print SKIP and are not counted as passes.
The selftest uses a TemporaryDirectory. Six planted mutations (each new flag removed, the keyed gate removed, the
draft copying values, the draft shaped from the superseded seq) each failed at least one check when the tool was
written; four more (series rule off, a series accepting an equal week, the decisive-field rule off, digit-string
lists rejected) each fail at least one check now. The five cases added after the second review (the earlier-week
correction, digit-string weeks, the H-TREND-1R forward subject, and `--draft 1` with and without filling) each
failed before their fix, and so did the six added after the third review (an earlier week re-scored, week 2
re-scored, `--draft 9` naming the rival, that draft filled in, the duplicate pointing at CURRENT seq 2, BROKEN once).
The nine added after the fourth review fail when their fix is removed in a scratch copy (PROSE_DISAGREES narrowing,
the draft naming every duplicate copy, series inheritance, the draft restating an inherited series field, the FORKED
duplicate line, the directory message).

**On the real chain, seq 5 is linked** (`corrects_seq: 4`, and its prose "chain seq 4" agrees). The TEXT_ONLY case
for seq 5 is tested on a copy with `corrects_seq` removed. The real text-only correction is seq 3.

## What it does NOT do

- It never writes, locks or touches a chain. `--draft` prints a body in which every content value is a `<...>`
  placeholder. The field names come from the line's CURRENT entry, plus the fields of every CURRENT entry that
  corrected some of the line's fields. Reference values are printed separately, each from the latest entry of the line
  that holds the field; a field corrected by an entry that does not restate it is marked CORRECTED and its old value
  is not printed; timestamps and `why` are not printed. A value is never pre-filled, so an unedited draft cannot
  bring back a superseded figure. The owning script fills it in and appends it with
  `tv_core.chain.Chain(path, kinds).append(kind, body)`. A draft for a seq that is already superseded, for a FORKED
  line, for a seq with an unlinked FORKED_CURRENT rival, or for a seq whose fields were partly corrected, names every
  such entry too (`--draft 4` gives `corrects_seq: [4, 6]`, `--draft 1` gives `[1, 3, 7]`, `--draft 9` on a re-scored
  week 3 gives `[9, 11]`). A draft for a DUPLICATE_UNLINKED copy, or for the entry it copies, names every copy
  (`--draft 1` on `forward_plans` gives `[0, 1]`).
- **Exit 1 can be permanent.** A flag about history - DUPLICATE_UNLINKED, TEXT_ONLY_CORRECTION, PROSE_DISAGREES,
  STALE_TARGET - describes entries the chain really holds, and an append-only chain keeps them. A correction never
  clears it: after a filled correction naming `[0, 1]`, `forward_plans` still reports DUPLICATE_UNLINKED at 1, and
  after the `--draft 1` correction `hypotheses` still reports TEXT_ONLY_CORRECTION at 3. Both real chains therefore
  exit 1 whatever is appended. What a correction fixes is the CURRENT and "quote" lines (one CURRENT entry, no
  FORKED_CURRENT, no new flag), not the exit code. Compare the flag set before and after, as the selftest does.
- It does not decide that a correction is right. It shows which entry is the latest word, and a guessed link stays a
  guess until a new entry gives the seq.
- It does not repair a torn tail (`tv_core` `repair_torn_tail`) and does not judge forks between writers
  (`writer-seq-fork-scan`, `chain-fork-guard`).
- Series and decisive fields are recognised by name only (`forward_weeks`, `week`; verdict, p, Sharpe ...). A series
  counted in another field needs `--series`, and a contradiction in a field with another name is caught only when the
  later entry restates half the earlier's content. A correction that drops the series field inherits it only when
  every target is in one series subject with one value; one naming points of different weeks (or a series point and
  the book score) without a series field stays in the plain subject, where it can sit beside the book score as a
  second CURRENT entry: read its trail.
- PROSE_DISAGREES reads seq numbers out of prose. It does not flag a seq of another subject, a seq a target already
  supersedes, or a missing or later seq, so a mistyped link to another subject's seq is caught as DANGLING only if
  `corrects_seq` holds it, never from the prose.
- `wild/score.py` scores every hypothesis on each run, and `forward_weeks` changes only when a new weekly bar
  arrives. Two runs in one week (or two before any forward data, `forward_weeks: 0`) write the same body apart from
  `scored_utc`, which is reported as DUPLICATE_UNLINKED and exits 1. That is true (two unlinked copies of one point)
  but routine for that scorer: the duplicate line names the entry to quote, and nothing else is wrong.
- It does not follow `wild/score.py`'s amendment rule. score.py takes `sequential_test` from the LATEST amendment of
  a hypothesis (`amend[-1]`); on the real chain that is seq 7, a wording correction with no `sequential_test`, so
  score.py would compute no SPRT for H-TREND-1, while this tool says seq 1 stays CURRENT for `sequential_test`. An
  unlinked second amendment with a new `sequential_test` is FORKED_CURRENT here (`_test` is a decisive name), where
  score.py would simply use it. Trust neither silently: a sealed test changed without a link is worth the flag, and
  score.py's rule is worth a fix in score.py (outside this skill).
- Whole-versus-field is a heuristic based on shared field names and quoted phrases. Read the trail before quoting a
  field that a partial correction touched.
