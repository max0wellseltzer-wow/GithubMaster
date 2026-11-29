---
name: crispr-errata-immunity
description: Grow a library of past-bug signatures (CRISPR spacers) straight from the errata files - each code span an erratum quotes in its BUG half (before "now", "fixed", "instead") becomes a whitespace-tolerant token regex tagged with its erratum id, skipping commands and bare names - then scan only the ADDED lines of a diff (git diff or a patch file) and flag every line that re-introduces a recorded bug shape, with file, new line number and erratum id; a line carrying the marker crispr-ok E<n> is an accepted deliberate use. Use this whenever a change is about to be committed or landed, when Max asks "are we repeating an old mistake?", "did that bug come back?", after new errata are written (grow), and as one step of a precommit or landing check. Pairs with scar-to-rule and prion-guard.
---
# crispr-errata-immunity

Catalogue name: `crispr-errata-immunity` (row 32 of CATALOG_JUDGED.md, 2026-10-16).

## The problem
Bacteria keep snippets of past invaders and cut any new DNA that matches. The workspace keeps errata
(tv-core/errata.md E1-E24, tv-blend/errata.md ...) but nothing reads them when code changes: scar-to-rule counts
failure classes, prion-guard hunts one hand-written signature across a tree, code-kaleidoscope lenses are hand
written, and precommit-bundle runs none of them on the diff. The 2026-10-16 judgement asked for a signature library
grown automatically from errata and run on every diff. Run on the real errata (read-only) on 2026-10-16 it grew 4
spacers, among them `os.name == "nt"` (tv-core E24, the mypy narrowing bug) and `--only-binary=numpy` (tv-blend E9).

## Procedure
1. `grow` from every errata file into one spacers.jsonl. It appends only new ids, so rerun it after errata change.
   Read the new spacers: delete a row that is a fix, not a bug; hand-write a row with your own regex when the
   erratum quotes nothing.
2. `scan` the diff before commit or landing. Each hit names the erratum it repeats.
3. A deliberate use stays: add `crispr-ok E<n>` (or `crispr: ok E<n>`) on that line (a reviewer can grep for them).
4. When an erratum has no code span, write one into it next time - errata that quote the bad code immunise.

## The tool (grow output is a real run on the errata; the scan lines are illustrative)
```
python crispr.py grow C:\Autotrade\tv-core\errata.md C:\Autotrade\tv-blend\errata.md --out spacers.jsonl
+ C:/Autotrade/tv-core/errata.md:E24#1     os.name == "nt"
4 new spacer(s), 4 total
git diff --cached | python crispr.py scan spacers.jsonl -
tv_core/chain.py:11  repeats tv-core/errata.md:E9#1  `str(rel)`  | p = str( rel )
1 hit(s) against 4 spacer(s)
python crispr.py --selftest
```
Exit 1 on any hit. Errata files may be CRLF; continuation lines (indented) belong to the entry above.

## Proof
Selftest 9/9: three bug spans harvested from a CRLF errata file, the fix-side span and command, short and bare-name
spans skipped, a span on a continuation line kept, `str( rel )` with odd spacing caught at the right new-file line,
`datetime.now ()` caught, the `crispr: ok E9` line accepted, removed lines not flagged, file name read from `+++ b/`.
Planted 6, caught 6 (fix half not cut off, exact-text instead of token regex, removed lines scanned, ok-marker
ignored, continuation lines dropped, line numbers frozen).

## Pairs with
scar-to-rule (classes of failure), prion-guard (spread of one bad pattern), code-kaleidoscope, precommit-bundle
(where scan belongs), land-a-change, immune-memory.

## Provenance
- skill-foundry dry run 2026-10-16: `crispr-errata-immunity: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 32 (PARTIAL: code-kaleidoscope, prion-guard, scar-to-rule); CROSS_POLLINATION_SKILLS_2026-10-13.md line 99.
