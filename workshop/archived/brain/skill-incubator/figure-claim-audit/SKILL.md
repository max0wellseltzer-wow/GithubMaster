---
name: figure-claim-audit
description: Check a percent matches its count, and find stale numbers left after a fix. `algebra` recomputes, sentence by sentence, the linked counts and rates a document states - 'k of n (p%)', 'E expected among m' (either order), 'Wilson / Clopper-Pearson upper U' at its stated level and sides, 'P power at T, T' for 80%' (one- or two-sided), 'N passed' - with a tolerance from the digits written, names the other k/n or cited record that reproduces a stray number (MIXED_SOURCE), reports what wording cannot settle (a percent that may be a size, a rate the claim is not tied to, a bound that names no method) as UNASSESSED (exit 2) rather than guess, and flags a record cited as the source that lacks the k/n; `sweep` greps the branch's changed markdown plus brain/, skill-library/, plans/ and handoffs/ for each figure in a register of overturned figures and marks every hit CORRECTED, STALE, QUOTED, HISTORY or (in a chain) NEEDS_NEW_ENTRY. Run both: copies that state no rate are caught only by `sweep`. Use before a ledger, README, skill, handoff, plan or reply that states counts and rates is committed, posted or copied; when Max pastes claims to 'address fully'; and when a published figure is overturned, before the correction is called done. Also for: recompute k of n and the percent; grep for an old number after a correction. Pairs with peer-verify, numbers-pass, number-clash, suite-count-honesty and compute-then-prose.
---

# figure-claim-audit

It checks that each percent matches its count and each expected count its rate, and that no copy of a corrected
number is left behind.

**Why.** On 2026-11-07 one session published two numbers that cannot both be true, and then left copies of them
behind after correcting them.

- On the first code, the pooled correlated null passed 35 of 440 template verdicts (8%). The same sentence gave 1.25 as the number of
  lucky survivors to expect among 11 templates. *(Corrected: the 1.25 is 11 x 25/220 from the seeds-101-120 run
  alone, the only run the cited record holds (25 of 220 at
  `wild/runs/2026-11-07/observatory_weekly_38_final.txt`:72); the pooled rate gives 11 x 35/440 = 0.875.)*
  This is `review_confirmed.json[17]`, on `skill-library/correlated-null/SKILL.md`:37. *(Numbers in brackets are
  0-based positions in that JSON list; its entries carry no id field.)*
- wild/README.md line 46 kept 'Zero false survivors in 33 verdicts' from a superseded run (`[16]`; the review
  paraphrased it as '0 of 33', and the register matches both forms). *(Corrected in d5770860.)*
- The handoff `brain/handoffs/2026-11-07_0805_c853c4f4_wild-power-observatory.md`:29 says the wild suite had 67 passed.
  *(Corrected: 67 matches no commit; 3ef3a790 collects 57. `[20]`.)*
- Max's P27 repeated the pair as "about 8% ... about 1.25 surviving strategies out of 11". 11 x 8% = 0.88. *(That
  figure is corrected above.)*

Commit d5770860 corrected the figures it knew about. At 11:39Z the coordinator wrote "every place that still quotes
the old numbers. Finding them all" and grepped by hand. Stale copies survived, and most of them cannot be caught by
arithmetic, because they state no rate to check against:

| copy | as first written (still there) | caught by |
|---|---|---|
| ledger :308 | the 8% pooled rate beside 1.25 lucky survivors of 11 | `algebra` (MIXED_SOURCE: the pooled rate gives 0.875) and `sweep` |
| PLANactive :14065 | the same pair | `algebra` (INCONSISTENT: 0.875; the 25/220 it came from is not in that block) and `sweep` |
| handoff :18 | 1.25 survivors of 11, as the correlated null's prediction | `sweep` only: no rate in the sentence |
| brain note :38 | 1 survivor of 11, the correlated null's prediction being 1.25 | `sweep` only: no rate in the sentence |
| handoff :29 | `pytest wild/tests`: 67 passed | `sweep`, or `algebra --pytest` (collects the suite) |
| handoff :58, PLANactive :1391 | the first-code rate in slash form beside 0/220, with no word of the leak | `sweep` only (the register's slash form) |

The ledger's :385 is not a surviving copy: it puts the old claim in quotation marks and answers it in the same item
(The 8% was the gate leaking. Fixed, ...), so `sweep` reports it QUOTED. Template 11's 'on 2026-11-07 it was' column
records what was said that day, so `sweep` reports it HISTORY. Run both modes; neither alone finds every copy.

## How

1. **Before a document goes out:** run `algebra` on it. Read every INCONSISTENT and MIXED_SOURCE line before you
   edit: the tool ties numbers by their wording, not their meaning (see "What it does NOT do"). Where the numbers really
   are one count and its rate, fix the text, or say in it which source each number comes from. Fix
   CITED_RECORD_LACKS by citing the record that really holds the figure.
   NAMED_FILE_LACKS is informational: a file named near a k/n (e.g. 'root `WORKSTATION.json` had drifted') but not
   as its source. If it is in fact the source, cite it as one and the check becomes binding. CITED_RECORD_PARTIAL is
   informational too: the cited record states the zero of a '0 of n' ('Kraken 38 real survivors: 0', on a line sharing
   a word or number with the claim) but not the n, as at PLANactive :14070; cite the record of the n if one exists.
2. **When a figure is overturned:** add it to a register (a JSON list) in the same change that corrects it. Give each
   entry a regex (every written form: 'N of M' and 'N/M'), names, context words, `fix_context` words (what a
   correcting sentence says: the new value, the fixing commit; not a word as common as 'gate' or 'pooled'), the
   corrected value, why it changed and the fixing commit. Then run `sweep` and leave no STALE line behind.
   - A copy is CORRECTED once one sentence in its paragraph or the next names the figure and either carries one of
     the entry's own markers in the figure's own clause (a clause ends at ';', ': ', ', and', ', but'; a ';' inside
     an aside that does not hold the figure does not end it), or carries a generic marker ("corrected", "first
     written as", "overturned") together with one of the entry's context or `fix_context` words (with none, the full
     registered figure). The generic marker must sit in the figure's own clause, label the sentence ('Corrected: ...',
     '*(Corrected: ...)*', 'Corrected 2026-11-07 after the review (...): ...'), or point back at it from a later clause
     ('...; a second amendment corrects it', 'it was corrected'). 'We corrected a typo in section 1.25', 'fees were
     corrected to 8%' or 'We corrected the table layout; the 1.25 row moved' next to a stale copy does not correct
     it, nor does 'The leak report is pending; the gate passed N of M'.
   - A denied marker is no marker: 'not a leak', 'it was never wrong', 'never corrected', 'the gate leaks nothing'.
     'Fixed' as an adjective ('the fixed code agrees') names the new code; it answers nothing.
   - A sentence whose figure clause states the figure as the result after the fix repeats it; it does not correct it:
     'after the leak fix ... passed N of M', 'once the leak was closed, ... still passed', 'on the fixed code N of
     M', 'the fixed gate, with no leakage'. A figure negated there still corrects ('after the fix, not about 27%').
   - A copy is QUOTED (not stale) when the figure sits inside quotation marks and the text outside them, in the same
     list item, refutes it ("corrected", "leaking", "Fixed, ...", "wrong", "no longer"...), not denied. A quote with
     no answer, or whose answer affirms it ('still stands; it was never wrong'), stays STALE.
   - A copy is HISTORY (not stale) when it sits in a table column whose header records what was said then ('on
     2026-11-07 it was', 'as first written', 'originally').
   - A chain hit is NEEDS_NEW_ENTRY until a later entry corrects it. Limit 5 applies: append a new entry, never edit.
   - Files of Max's own words are skipped. Limit 4 applies: answer a wrong figure there in a new note.
3. **If the inputs could be wrong:** send them to `peer-verify`. A sum can be self-consistent and still wrong, as the
   power figure was (see below).

## The tool (ships with this skill): `figure_claim_audit.py`, pure stdlib, selftest 107/107

(106/106 plus one SKIP where pytest is not installed: the COUNT_MISMATCH step needs it, and says SKIP rather than pass.)

```
python figure_claim_audit.py algebra FILE... [--root DIR] [--pytest DIR[=LABEL]] [--quiet] [--json]
python figure_claim_audit.py register > reg.json         # the 2026-11-07 register: [16], [17], [20] + the power fix
python figure_claim_audit.py sweep --register reg.json [--base origin/main] [--files F...] [--quiet] [--json]
python figure_claim_audit.py --selftest
```

- **Exit codes.** It exits 1 on INCONSISTENT, MIXED_SOURCE, STALE, CITED_RECORD_LACKS, COUNT_MISMATCH or
  NEEDS_NEW_ENTRY; else 2 on UNASSESSED; else 0. UNASSESSED means the wording cannot settle it, so read it: a percent
  that disagrees with a k/n it may or may not be the rate of; an expected count that disagrees with a rate the
  wording does not tie to it; a bound that names no method, or a method other than Wilson or Clopper-Pearson; a JSON
  record that holds only the n of a k/n as a field; a power claim whose alpha is named but not readable; and, in
  `sweep`, a copy whose own sentence also states the corrected value or its input with no marker.
- **Informational (exit 0):** CITED_RECORD_SILENT (the cited file states no k/n at all), CITED_RECORD_PARTIAL,
  NAMED_FILE_LACKS, QUOTED, HISTORY.
- **What `algebra` reads: expected counts.** 'E expected' in both orders: 'predicts about 0.9 among 11' and 'about
  0.9 of 11 survivors expected' / '0.9 survivors of 11 templates are expected'. Its m is the number after
  'among/of/out of/in' tied to the claim, else one in the sentence (or the sentence before, within the paragraph)
  that is not the base of a k/n: the 'of 100' in '10 of 100 verdicts' is that rate's own n, and m x k/n would just
  give back k. With no such m it gives no verdict ('2 survivors expected from 20 templates', '11 templates should see
  0.875 survivors expected': 'from', 'over' and a number before the claim are not read as m). 'Expected' used as an
  adjective ('answers with expected numbers', 'the expected values') is no claim. Its rate is the nearest
  k/n or percent before it in its own sentence, else the first one after it in the same clause ('..., given 10 of 100
  nulls passed'), else the last one in the sentence before; across a blank line only when the claim points back to it
  ('Luck alone therefore predicts', 'That predicts', 'so'). The rate gives a verdict only when the wording TIES it
  to the claim: nothing but a ';' or a comma between them in one sentence ('k of n (p%); about E of m
  expected'), a pointer back ('so', 'therefore', 'given', 'which', 'That predicts'), or a unit in common (the claim's
  nouns, cut to 6 letters, appear in the rate's clause: 'k of n template verdicts' ... 'among m templates').
  An untied rate - across ', and' / 'but' / 'while', or in the sentence before with no pointer and no common unit -
  may be another quantity ('The scan found k of n symbols, and Max expects about E fills among m days'; 'We ran
  k of n brokers. The algorithm predicts E among m bars'), so a disagreement there is UNASSESSED, and an agreement
  CONSISTENT. A tied rate in other units ('k of n symbols; we expect E fills among m days') is still read as the
  rate: the unit test only ever adds a tie, it never cuts one.
- **What `algebra` reads: a percent and its k/n.** A percent is the rate of an earlier k/n only when something links
  them: an opening '(', '=', ',', ':', a dash, 'or', 'i.e.', 'that is' or 'rate', with at most three plain words
  between the k/n and the link and nothing between the link and the percent ('N of M together, p%'; 'markets rose
  (p%)'; 'in M template verdicts, rate p%'; markdown emphasis is ignored). Only a link straight after the k/n ('k of n
  (p%)', 'k/n = p%') gives a verdict when they disagree; with words between ('N of M markets fell (p%)', 'N of M
  verdicts, p%') the percent may be a size, not the rate, so a disagreement there is UNASSESSED (exit 2), and an
  agreement CONSISTENT. With no link the percent is a size, level or target of its own and binds to nothing: '3 of 10
  markets fell 12% this week', '5 of 20 trades hit the 2% target', 'brokers charge 0.26% per side', 'Selftest 8/8: ...
  gives H2 92.5%'. When words stand before an opening '(', the percent must be all the parenthesis says ('(50%)',
  '(50% of the marked)'), not the start of an aside ('95/95 limit (95% probability at 95% confidence)'). A link does
  not bind across 'and', 'but', 'remaining', 'rest' or 'other' (nor ';' or a table '|'), nor to a percent that names
  its own base ('30% of gross returns') or is a change or a comparison ('79% cheaper', '0.5% against 0.7%'). Older
  rules stay as a second guard and no longer decide any selftest case: a comma not followed at once by the percent, a
  closed '(...)' aside, another percent between, and tolerance or level words before the percent ('within', 'worst
  error', 'at a ... stop', 'by'). An ordinal ('day 3 of 30', 'Version 2 of 5', 'Trial 2 of 6', 'Commit 3/5', 'Seeds
  101/120'), a year pair ('2027/2028') and math ('pi^4/15') are not k/n; a time frame after a determiner or a length
  ('Each week 3 of 10 markets', 'In the 20-day window 7 of 20') is the span of a count, so its k/n is read. Thousands
  separators are read ('1,234 of 5,000'), in the document and in a record. A slash k/n may end a sentence ('passed
  57/57.'). A US-style date after 'on', 'by', 'since', 'until', 'before', 'after', 'through', 'dated', 'due', 'as of'
  or a weekday ('Fees rose on 10/31') is no k/n.
- **What `algebra` reads: a bound.** 'upper U%' is checked against the k/n before it in its sentence or the one
  before, at the method, level and sides its own phrase names: Wilson or Clopper-Pearson ('exact'), the level from
  '99% Wilson', 'Wilson 99%' or '95% CI' (95% by default), one-sided only when it says so ('one-sided 95% Wilson
  upper 0.61%' is 0.611%; 'Clopper-Pearson upper 0.84%' is 0.835%). A bound with no method named is compared with
  Wilson 95% two-sided: CONSISTENT when it agrees, UNASSESSED when it does not (another method may be meant). Another
  method (Jeffreys, Agresti-Coull, Wald, Bayesian, Hoeffding, rule of three...) is UNASSESSED. 'the upper 10%', 'in
  the upper 10% of volume', 'upper 10% by Sharpe' (an article before 'upper', or 'of/by/in/among' after the percent,
  with no 'Wilson', 'bound', 'CI' or method word) is a percentile, not a bound, and is not read at all.
- **What `algebra` reads: power.** 'P power at T; T' for 80%' is T' = T x ((z_a + z_target) / (z_a + Phi^-1(P)))^2,
  with alpha 0.05 unless 'alpha 0.01', 'significance level 1%' or '1% significance' names another (an alpha it cannot
  read is UNASSESSED). 'two-sided' / 'one-sided' (or '-tailed') picks z_a; with neither named, both are tried and
  either one agreeing is CONSISTENT ('50% power at 52 weeks (two-sided); 2.0 years for 80%' is 2.04 years two-sided).
- **Tolerance.** Half a unit of the last digit written, plus a tenth for a value rounded twice (0.83488 -> 0.835 ->
  0.84), so 0.55 of a unit; +/-15% after 'about', 'roughly', '~'.
- **Citations.** A record holds a k/n written out ('gave 0 of 220.', 'passed 57/57.'), as the sum of two of its own
  k/n, or, in a .json / .jsonl record, as two integer fields of one object ({"collected": 57, "passed": 57} holds
  '57 of 57'; the detail names the fields). A JSON record that holds only the n as a field is UNASSESSED: fields are
  never combined ('passed' + 'failed'). A citation vouches only for a k/n within 160 characters, with no ';', no ', and' / ', but' and no
  other citation between ('5 of 45 ..., and the NEXT line asking Max to answer ... in `progress.txt`' cites nothing),
  and for a k/n after it only in its own sentence ('recorded in `x.jsonl` (...). That is 7%, under the kill line (3
  of 20)' cites nothing).
- **MIXED_SOURCE names an origin** only from the claim's own block (a paragraph, or a list item with its indented
  continuation) or the block before it, or a record cited there. A match further away is as likely a coincidence
  (11 x 12/50 = 2.64 would 'reproduce' a stray 3), so the claim stays INCONSISTENT with no origin named.
- **Pooled records.** A pooled k/n counts as present in a record when two of the record's own k/n sum to it. For
  example, 0 of 440 is 0 of 220 (:4) plus 0 of 220 (:5) in `address_four_limits_v2.log`.
- **The selftest** replays the record's own text, verbatim:
  - ledger lines 303-308;
  - the observatory record's lines 72-78;
  - correlated-null/SKILL.md before d5770860;
  - Max's P27;
  - the handoff, the brain note and PLANactive §51.0 at 621ccfd8;
  - chain seq 1 and seq 3;
  - a fake 57-test suite;
  - ledger lines 381-387, template 11 lines 21-23, PLANactive :7205 and :14066-14070, address_four_limits_v2.log
    lines 3-5 and the wave1 handoff :66-67 (working tree, 2026-11-07);
  - the second review's probe sentences (ordinals, 'at a 15% stop', comma, '|', 'cheaper', 'within', 'against', a
    closed aside, '^'), each verbatim from its probe file or the corpus line it falsely tied;
  - the third review's probe files (`skv/p3/l1-l4.md`, `b5.md`; `skv/alg/x1.md`, `x2.md`, `x4.md`) and probe
    sentences, verbatim, and holdout-calendar-audit/SKILL.md :23-25 (working tree, 2026-11-07);
  - the fourth review's probe files (`skv/r4/c2.md`, `c4.md`, `clean.md`, `catch.md`, `sw/s1`, `s4`, `s9`, `s11`),
    the skill-library lines it found falsely tied (heritability :12, lot-acceptance :37, vibration-dynamics-engineer
    :130, nuclear-engineer :47, forecast-outcome-crucible :8), BRIEF_section4 :509, the archived STRUCTURES :59 and
    oh-wow agent plan :303/:335/:377, and the handoff :58, PLANactive :1391 and ledger :323-326 lines (working tree,
    2026-11-07);
  - one control per rule added in the fourth review, and for the link, clause-word, own-base, change-word and
    ordinal rules: a mutation that drops any one of them fails the selftest (the second-guard rules have none);
  - the fifth review's probe files, verbatim (`skv2/p/cite1.md` :1, `cite2.md` :3, `cite3.md`, `cite4.md` :1 and
    their `rec/` records; `clean1.md` :3/:5/:7/:11; `clean2.md` :1-7/:11/:15/:19; `sw/a1`, `a2`, `a4`), the
    fourth review's `sw/s13` table, and one control per fix. A mutation that reverts any one fix (the record's
    sentence end, the slash k/n's sentence end, JSON fields, the JSON half, the bound's method, level and percentile
    rules, the double rounding, the power's sides, the expected count's tie, the date rule, `near`, the corrected
    value beside the figure, the table cell, the derivation marker) fails the selftest. The new 'upper/lower/top/
    bottom' word before a percent is a second guard and has no case of its own.

  It checks, among others:
  - MIXED_SOURCE for the ledger's 1.25, naming the 25/220 of line 305 as its origin;
  - CITED_RECORD_LACKS for the first-code pooled rate cited to the seeds-101-120 record;
  - INCONSISTENT at 0.88 for P27;
  - COUNT_MISMATCH 67 against 57 collected;
  - the three STALE copies;
  - NEEDS_NEW_ENTRY, which turns to CORRECTED once seq 3 is appended;
  - the review's two number-first probes, INCONSISTENT at 0.88 (11 x 8%) and at 0.875 (the pooled first-code rate);
  - clean text exits 0: '5 of 10 markets rose, and fees cost 30% of gross returns', 'the remaining 88%', 'Phase 2
    of 3 is done; 40% of the cards remain';
  - no CITED_RECORD_LACKS on PLANactive :7205; ledger :385 QUOTED; template :23 HISTORY; an unanswered quote STALE;
  - each false tie above clean, while the plural 'markets gave k of n' straight before an '(' percent still binds and
    reports INCONSISTENT (a word before a comma link reports UNASSESSED);
  - an unrelated correction naming '1.25' or '8%' nearby leaves the stale copy STALE;
  - 'luck expects 3 of 11' three paragraphs below 12/50 is INCONSISTENT with no origin named;
  - PLANactive :14070 CITED_RECORD_PARTIAL (exit 0), and a zero sharing no word with the claim still
    CITED_RECORD_LACKS; wave1 :67's 26 of 30 vouched for by the file cited beside it, not by DECISIONS.md a line up;
  - the third review's five inverted copies (the figure tied to the fixed code), a marker in another clause, and
    'pooled fees were corrected' all STALE; 'On the first code it passed N of M, and on the fixed code 0 of M', an
    aside's ';' before the figure, a negated figure and holdout-calendar-audit :24 ('before 979fd041') CORRECTED;
  - 'given 50 of 100 nulls passed' after the claim used as its rate (x1: MIXED_SOURCE, not CONSISTENT; x2:
    CONSISTENT), and no rate taken from another paragraph the claim does not point back to (x4: no verdict);
  - 'Trial 2 of 6', 'Release 1 of 3', 'Commit 3/5', 'Seeds 101/120' and 'by 20%' clean; the 'Each week' and
    '20-day window' frames still read as counts (UNASSESSED: a verb stands before the '(');
  - (fourth review) c2 :1 and c4 :3-5 give no verdict (no m but a k/n's base); the four unlinked percents of clean.md,
    the five skill-library lines and BRIEF :509 clean; forecast-outcome-crucible :8 and STRUCTURES :59 cite nothing;
    'with expected numbers' is no claim; catch.md :9 (thousands) and :7 (a k/n in bold, then 'verdicts (p%)') read;
    'markets fell (p%)' UNASSESSED with exit 2, a bare thousands-separated k/n with a wrong '(p%)' INCONSISTENT; a
    record writing '1,234 of 5,000' vouches for it; s11 ('not a leak'), s9 ('never wrong', 'the fixed code agrees'),
    'leaks nothing', s4 (a layout correction in another clause), s1, handoff :58 and PLANactive :1391 (slash form)
    STALE; ledger :325 ('a second amendment corrects it') and a '*(Corrected: ...)*' label CORRECTED;
  - (fifth review) the observatory record's :72, which ends its sentence on the k/n, vouches for the claim citing
    it, and so do sentence-final 'k of n.' and 'k/n.' records; a JSON object with both counts as fields vouches,
    one with only the n is UNASSESSED, and one with neither is still CITED_RECORD_LACKS; the 99%, one-sided and
    Clopper-Pearson bounds of the probe are CONSISTENT, the two percentile phrasings are not read, a level percent
    right after the '(' is no rate, and an earlier phrase's method word does not make a percentile a bound, while a
    Wilson 99% bound written at the 95% value is INCONSISTENT and a bare or Jeffreys bound UNASSESSED; the
    two-sided power claim CONSISTENT and a wrong two-sided figure INCONSISTENT; the three untied expected counts
    UNASSESSED and a tied one (a common unit across ', and') INCONSISTENT; the 'on' date clean and a slash k/n with a
    wrong percent INCONSISTENT; `sweep`: the profit-factor and Binance-symbols collisions are no hits, a4 CORRECTED,
    two unmarked explanations UNASSESSED, a bare copy and s13's inverted table row STALE.

## What it does NOT do

- It does not judge inputs. On 2026-11-07 the first power figures (52 weeks at about 27% power; about 292 weeks for
  80%) passed the algebra. They were still wrong, because breadth was counted twice: 0.90 was already a book Sharpe.
  *(Chain seq 3 corrected the about 27% to 23% at face value and 9% deflated.)* That is peer-verify's job.
- It reads wording, not meaning. It cannot tell a rate from a size when words stand between the k/n and the
  percent ('N of M markets fell (p%)' or 'N of M markets rose (p%)'), so it gives no verdict there: UNASSESSED,
  exit 2, never INCONSISTENT. A real mismatch written that way ('N out of M verdicts (p%)') is therefore not a
  failure either; read every UNASSESSED. Straight after the k/n ('N of M (p%)') a percent is always read as the
  rate.
- It reads only Wilson and Clopper-Pearson bounds, and a power claim only through the normal approximation above
  (a t-test, a SPRT or a simulated power is out of reach: such a claim may read INCONSISTENT when its own method
  gives another number, so say the method in the sentence, or read it). An 'upper U%' with a determiner before it or
  'of/by' after it and no method or 'bound' word is read as a percentile and skipped, so a real bound written as
  'the upper U% of the interval' is not checked.
- Units are compared only to ADD a tie between an expected count and its rate. A rate tied by wording alone ('k of
  n symbols; we expect E fills among m days': a ';' and no unit in common) is still read as the rate.
- A JSON record vouches for a k/n when one object holds both numbers as integer fields, whatever the keys: a
  coincidence (fields 'seed' and 'runs' that happen to equal k and n) passes. The detail names the fields; read it.
- The date rule needs the word before ('on MM/DD'); a bare 'MM/DD (p%)' is still read as a k/n.
- It parses only the phrasings above, so 'one in eight', 'Of 200 trades, 50 won (40%)', a percent more than three
  words after its k/n ('N of M rows were used for training (p%)'), a k/n with a verb in the link ('N of M
  would be p%') and an m after 'over' or 'from' ('E survivors expected over m templates') are not read, and an
  ordinal word straight before a real count hides it ('Week 3 of 10 markets rose (50%)'). A claim it cannot link to
  its inputs gets no verdict. That silence is not CONSISTENT. The binding rules trade recall for precision: '12 of
  300 passed; 4% of verdicts' and '12 of 300 passed, so 4% of verdicts' are left unchecked rather than risk a false
  INCONSISTENT.
- Over the top-level .md files of brain/handoffs, brain/ideas, ideas/ and plans/ on 2026-11-07 it leaves 4 binding
  lines: the ledger :308 and PLANactive :14065 copies, and a true rounding miss (919 of 1230 written as 74% is
  74.72%, in two plans), plus 2 UNASSESSED (39 of 128 written as 30.4% with 'RE-Bench runs' between; a true miss the
  wording cannot confirm). Their subfolders (archived dumps, 600-odd files) and every skill-library/*/SKILL.md leave
  none. Read each one before acting on it.
- An INCONSISTENT means the digits as written do not agree; read the sentence before editing it. A truncated rate
  (30.47% written as 30.4%) is reported, because the tolerance is 0.55 of a unit of the last digit written.
- `sweep` finds only the figures in the register, in the forms its regex names. A figure nobody registered is
  number-clash's job. An entry may list `near` words (the 2026-11-07 register does for 35/440 and 1.25): a hit
  counts only with one of them within 40 characters, so 'Liquidity filter: 35 of 440 Binance symbols' and 'a profit
  factor of 1.25' are no copies. The price: a real copy written with none of those words beside it ('it passed N of
  M on the shuffles', with 'null' further away) is not found, and a hit with no `near` word is never reported at
  all. Keep `near` broad.
- Its correction rules read wording too. A sentence that names the figure and also states a corrected value or input
  from `fix_context` ('1.25 survivors of 11; the 25/220 run alone gave it') is UNASSESSED (exit 2), not STALE: it
  may explain the figure or compare against it. Unless the figure's clause states the figure as the result after
  the fix ('after the fix N of M'), which stays STALE, as does a copy in a table cell of its own ('| 0.875 | 1.25
  |' under 'originally | now'). An aside in parentheses that does not hold the figure ('(it collected 57 at
  3ef3a790)') does not count. A copy with no corrected value, no marker and no pointer back ('the table was fixed
  later; see 1.25 above') stays STALE: the copy states the figure and nothing in its sentence answers it.
- It never edits a file. It does not decide which of two clashing numbers is right; the record decides.
