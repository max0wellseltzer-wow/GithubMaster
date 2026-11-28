---
name: claim-status-labels
description: Lint research output rows (JSONL or CSV from research-spine, a scan, a findings table) so every claim carries an access label (RAN, READ, ABSTRACT, RECALLED, NOT-ACCESSED) and a status (proved, computer-assisted, numerical, cited, conjectured), and the status does not outrun the evidence - a numerical claim needs a receipt file that exists and access RAN, a cited one needs a source that was actually read, a proved one needs a proof pointer, and a conjecture worded as "confirms" or "shows that" is OVERSTATED. Use this whenever research output is written or published, before a findings table goes into a receipt, mailbox post or decision, when Max asks "which of these did we actually run?", "is this proven or a guess?", "label the claims", and in any research-integrity pass over a structured table. Paper-only research. Pairs with source-labels and research-spine.
---
# claim-status-labels

Catalogue name: `anastomose-ledgers` (row 22 of CATALOG_JUDGED.md, 2026-10-16).

## The problem
The 2026-10-16 judgement rated "claims outrunning evidence" High: research-spine outputs carry neither an access
label nor a status, so a remembered number, a cited paper nobody opened and a rerun measurement look identical in
the table. source-labels tags prose ideas REAL/IMAGINED/FABRICATED; research-integrity defines access labels and
statuses for write-ups; neither checks a structured output row by row or ties a numerical claim to a receipt file.

## Procedure
1. Add the fields to the producer (spine, scan, findings script): `claim`, `access`, `status`, and `receipt`,
   `source` or `proof` as the status needs. Existing column names can be mapped with `--map`.
2. Run the linter on the output before it is quoted. Exit 1 lists each bad row with its problems.
3. Fix by evidence, not by relabelling upward: rerun and save a receipt, read the source, or lower the status to
   conjectured and soften the wording.
4. Keep the linter in the publishing step (a check script or precommit-bundle) so unlabeled rows cannot ship.

## The tool (example output is illustrative, not a recorded run)
```
python claim_labels.py C:\Autotrade\shared\spine_claims.jsonl --base C:\Autotrade
row 3     NO-RECEIPT                     forward hit rate 0.57 on 140 calls
row 7     CITED-UNREAD                   Hansen MCS keeps the top 3 models
row 9     OVERSTATED                     this confirms the trend edge is regime-invariant
6/9 rows clean
python claim_labels.py findings.csv --map claim=text,access=how,status=grade
python claim_labels.py --selftest
```
Access values are case-insensitive; receipts are resolved under `--base` (default: the file's folder).

## Proof
Selftest 12/12: a clean numerical row; UNLABELED; BAD-LABEL; NO-RECEIPT for a missing file; NOT-RUN for a recalled
number; CITED-UNREAD; NO-SOURCE; NO-PROOF; a conjecture saying "confirms" is OVERSTATED; a plain conjecture passes;
a numerical row saying "proven" is OVERSTATED; a CSV with mapped columns flags only the row without a receipt.
Planted 5, caught 5 (receipt existence not checked, NOT-RUN only for NOT-ACCESSED, OVERSTATED off, CITED-UNREAD
narrowed, access case not normalised).

## Pairs with
source-labels (prose ideas), research-spine (the producer), research-integrity (the labels' meaning), receipt-vault
(keeps the receipt reproducible), citogenesis-check (does the support reach a primary at all), numbers-pass.

## Provenance
- skill-foundry dry run 2026-10-16: `claim-status-labels: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 22 (PARTIAL: source-labels, research-spine); CROSS_POLLINATION_SKILLS_2026-10-13.md line 78.
