---
name: scratch-landing-audit
description: Sweep every session scratchpad and list only the source files whose content never reached any live repo (git blob hash of raw, LF and CRLF forms looked up in each repo and submodule, identical copies grouped), plus a census mode (merged from scratch-script-census) that gives each script its purpose from its docstring, clusters purposes across sessions and flags DUP and REPEAT scripts and orphans that never landed. Skips venvs, git clones, __pycache__ and personal-notes paths, read-only. Use this whenever Max asks what is stranded in scratch, before cleaning or archiving scratchpads, after a session ended with uncommitted work, when rescuing a dead session's code, or before writing yet another walker script.
---
# scratch-landing-audit

## The problem
Deep mine B (2026-10-16) diffed scratch copies of the project trees against `C:\Autotrade` with a one-off `treediff.py`
and cut 4,439 files down to 1 real never-landed item: almost everything in scratch is a copy of something already
committed, so a plain listing hides the one file that matters. The same day the unbuilt-skill mining found 7
hand-written scratch walkers across 2 sessions (`rescue.py`, `land_rescue.py`, `ledger_e.py`, `mine_scripts.py`,
`scratch_mine.py`, `catalog_scan.py`, `lst.py`). This is the one walker, with both questions.

## Procedure
1. `audit` the scratch roots against every live repo. Content counts as landed when its blob hash (raw, LF or CRLF form)
   is in a repo's object store, so CRLF checkouts and copies of committed files drop out. Read the UNLANDED rows only.
2. `census` the same roots when deciding what to keep or which walker to reuse: REPEAT and DUP clusters across sessions
   are scripts written twice; `[ORPHAN]` marks a script whose content never landed.
3. For each UNLANDED or ORPHAN item worth keeping, land it (land-a-change, branch-file-copy) or archive it before
   scratch-clean removes the folder.
Caveat: "in the object store" includes staged or unreachable blobs; a file committed only on a stray branch also counts
as landed (use branch-harvester to see whether that branch reached main).

## Tool
```
python scratch_landing_audit.py audit C:\Users\Max\AppData\Local\Temp\claude\C--Users-Max --sessions --repo C:\Autotrade --ext .py,.ps1,.sh,.bat
  UNLANDED  1  1428  4443f5bc:unbuilt/lst.py
  UNLANDED  1  2700  085faced:algolab_v14/algo-lab/src/algo_lab/credit.py
  scanned 1416 files, 1014 distinct contents, 695 landed, 319 UNLANDED, 0 skipped (too big or unreadable)
python scratch_landing_audit.py census C:\Users\Max\AppData\Local\Temp\claude\C--Users-Max --sessions --repo C:\Autotrade
  DUP  17 scripts  d7d9593f,e4e41a0f  theme: autotrade baby built code experimental opus
      d7d9593f:...  [ORPHAN]  | <docstring>
  1418 scripts, 823 clusters (17 DUP/REPEAT across sessions, 392 single), 321 orphans never landed
python scratch_landing_audit.py --selftest      # 14 PASS lines
```
Real runs 2026-10-16 (all sessions, scripts only): audit 78 s, census 42 s, numbers as above.
`--repo` also takes the repo's direct sub-folders that hold a `.git` (the submodules). Exit 0 clean, 1 something
unlanded or repeated, 2 bad arguments.

## Proof
Selftest 14/14 (CRLF copy counts as landed, never-committed file UNLANDED, cross-session copies grouped, pycache /
venv / clone / personal paths never walked, empty files ignored, DUP and reworded REPEAT clustering, unrelated script
SINGLE, purpose from docstring or comments, orphans, exit codes, refusals). Planted 7, caught 7 (`_work/p_scratch.json`).

## Provenance
skill-foundry dry run 2026-10-16: `scratch-landing-audit: PASSES ALL GATES (dry run - nothing created)` (top finder
hit scratch-clean norm 0.41). Sources [REAL: deepmine/B_e4e41a0f/treediff.py and FINDINGS.md 4.3; unbuilt/UNNAMED_FOUND.md
items 7-8 and lst.py]. scratch-script-census was merged in as `census` (same walker, same skip rules).

Pairs with scratch-clean (deletes; run this first), skill-finder, branch-harvester, land-a-change and branch-file-copy.
