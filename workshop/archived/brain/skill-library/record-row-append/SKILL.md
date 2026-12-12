---
name: record-row-append
description: Append one numbered ledger row - a D decision table row, an E erratum or a plain progress line - without writing a d1NN.py script, the number filled in as 1 + the highest id the file defines, the shape checked (cell count, [CLASS] on errata, indented continuation lines), CRLF or LF kept and a missing final newline added first; --skip-if-present (or --present-key TEXT) makes a re-run a no-op instead of a duplicate and refuses an explicit id already used for other text. Dry run by default; --write needs the open writer-pen claim, refuses if the file changed since planning and proves the old bytes are an exact prefix. Use this whenever Max says add a D row, record it as Dnnn, record a decision or ruling, log an erratum, write E-something, append a progress line, or you are about to write d175.py, d18N_row.py, fred_errata.py or any script that appends to DECISIONS.md, errata.md, progress.txt or UNVERIFIED.md. Pairs with decision-renumber, writer-pen and precommit-bundle.
---
# record-row-append

## The problem
About 72 hand appends of D/E rows and progress lines in 5 sessions (unbuilt/UNNAMED_FOUND.md #6: 085faced L1795,
2811, 4716, 4938, 6105, 6463, 7770; 4443f5bc L280, 535), plus one-off scripts `d67_root.py`, `d68_root.py`,
`d69.py`, `e20.py`, `d76.py`, `d77.py`. Each append is cheap, but the slips - a taken number, a missing [CLASS], a
row glued onto the last line, LF in a CRLF file - each became an erratum. decision-renumber gives only the number.
The first real dry run (2026-10-16) caught exactly such a slip: a 3-cell row offered to C:\Autotrade\DECISIONS.md
was refused - "the row has 3 cells, the last D row has 4" (ID | decision | source | status).

## Procedure
1. Get the id across branches first if branches are live: decision-renumber's `next_free_id.py --kind D`;
   pass anything it reports as claimed with `--also-taken`.
2. Dry run with `D?` / `E?` in the row; read the printed row and number.
3. Take the pen (writer-pen), then re-run with `--write --claim-id <id> --pen-chain <shared\writer.chain.jsonl>`.
   Gate on the exit code (pen-claim-gate): 3 = pen refused, 4 = the file moved under you - re-run the dry run.
4. Release the pen; announce the id on #41 if other sessions may claim ids.

## Tool
```
python row_append.py C:\Autotrade\DECISIONS.md --kind D --row "| D? | **Title.** text | Max 2026-10-16 | DECIDED |"
  DRY RUN - would append D166 to DECISIONS.md (LF):
  | D166 | **Title.** text | Max 2026-10-16 | DECIDED |
python row_append.py tv-blend\errata.md --kind E --row "- E? [CONCURRENCY] two writers appended at once"
python row_append.py FILE --kind D --row "..." --write --claim-id ID --pen-chain C:\Autotrade\shared\writer.chain.jsonl
  APPENDED D166 to DECISIONS.md (LF); pen claim verified; post-check OK
python row_append.py FILE --kind D --row "| D? | ... |" --skip-if-present [--present-key "Kraken pulls are switched on"]
  ALREADY PRESENT - D183 contains 'Kraken pulls are switched on'; nothing written      (real, 2026-10-24, read-only)
python row_append.py --selftest           # 22 PASS lines, SELFTEST OK
```
Idempotent mode: `--skip-if-present` exits 0 with ALREADY PRESENT when the same row is in the file (spacing and
line endings ignored; for `D?` any number), and exits 2 when an explicit id (D175) is already defined with
different text. `--present-key TEXT` (implies it) matches a reworded re-run by a phrase. Use it in every script
or command that might run twice - a re-run then never duplicates a row and never needs a `git checkout` undo.
Exit 0 ok, 2 bad args / bad shape, 3 pen refused, 4 changed under us or post-check failed. The claim id is
never printed. Default classes are tv_core.errata's CLASSES; `--classes` overrides.

## Proof
Selftest 16/16. Planted 10, caught 10 (any mention counted as a claim; EOL always LF; final newline not added;
cell count unchecked; class not required; pen hash not compared; race not detected; --also-taken ignored; a
released pen still accepted; dry run writes).

## Scars
- 2026-10-21..22 (max-24): the skill was never called; d175.py was rewritten 3 times (L6597-6772), then d182.py,
  d184_row.py, d185_row.py and fred_errata.py appended rows by hand. The description now names that moment.
- 2026-10-21 (max-24, L7187): a hand records script was re-run "to dodge duplicate lines", then `git checkout`
  reverted progress.txt and UNVERIFIED.md and undid the session's own notes. Fix: `--skip-if-present`.

## Provenance
skill-foundry dry run 2026-10-16: `record-row-append: PASSES ALL GATES (dry run - nothing created)` (top finder
hit decision-renumber norm 0.38). [REAL: unbuilt/UNNAMED_FOUND.md #6 - about 72 hand appends in 5 sessions]

Pairs with decision-renumber, writer-pen, precommit-bundle, toctou-append-audit.
