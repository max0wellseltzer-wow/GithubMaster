---
name: receipt-vault
description: Seal the exact inputs a published number depended on - sha256 and size of every input file, a copy of each under a size cap, the re-run command and the expected key=value numbers - and later verify it - inputs SAME / CHANGED / MISSING, vaulted copies OK / CORRUPT, and with --rerun restore the inputs into a fresh sandbox, run the command and say REPRODUCED / DRIFTED / NOT-RUNNABLE. Use this whenever a number goes into a receipt, report, decision row or mailbox post, whenever its inputs live in a temp scratchpad, cache or untracked folder, and when Max asks "can we still reproduce this?", "what data did this come from?", "pin the inputs", "will this survive a temp purge?". Pairs with content-store (raw bytes store), reproduce-before-rejudge (compare saved vs rerun numbers), receipt-report and numbers-pass.
---
# receipt-vault

Pairs with content-store and reproduce-before-rejudge: content-store keeps bytes by hash but has no notion of
"the inputs of this number plus its command"; reproduce_check.py compares a saved number with a rerun you made by
hand. receipt-vault ties the two together and makes the rerun itself, in a sandbox built only from sealed bytes.

## The problem (deep mine A 1.1, read 2026-10-16)
The resolver receipts' harvest caches (`resolver_cache` 256 KB, `prediction_cache` 4.9 MB, `thintail_cache`
1.6 MB) existed only in a temp scratchpad, not in git or C:\Autotrade. The 29 hand labels in main's
entity_resolver.py resolved 29/29 against that cache but 28/29 against a land clone's different copy, and
`resolution_criteria_result.json` differed (n_gated_pairs 3941 vs 3975) for the same reason. Had the temp folder
been purged, the published receipts could no longer be reproduced, and nothing recorded which bytes they needed.

## Procedure
1. When a number is published, seal it: every data file and the script that computes it, relative to one root,
   the command, and the numbers as `--expect key=value`.
2. Keep the vault outside temp (a data/receipts folder; blobs dedupe by hash).
3. Before re-judging or quoting an old number, `verify --rerun`. REPRODUCED -> the number stands on sealed bytes.
   DRIFTED -> the code or environment changed (go to reproduce-before-rejudge). NOT-RUNNABLE -> an input was over
   the cap and has since changed or vanished: the number is now unreproducible; say so.

## The tool
```
python receipt_vault.py seal VAULT resolver_labels --root C:/Autotrade/experiments --input resolver_cache/x.json --input calc.py --cmd "python calc.py" --expect labels_ok=29
SEALED resolver_labels: 2 inputs, 2 vaulted
python receipt_vault.py verify VAULT resolver_labels --root C:/Autotrade/experiments --rerun
receipt resolver_labels
  resolver_cache/x.json   3fa2...  live MISSING  blob OK
  expect: labels_ok = 29
    got:  labels_ok = 29.0  ok
VERDICT: REPRODUCED
python receipt_vault.py --selftest
```
(paths illustrative). Exit 0 INTACT/REPRODUCED, 3 INPUTS-CHANGED/DRIFTED, 4 NOT-RUNNABLE or refused.
Receipt names never overwrite; inputs must stay inside --root; output lines `key = value` or `key: value`.

## Proof (selftest 9/9)
Sealed toy calc reruns REPRODUCED in a sandbox; an edited input -> INPUTS-CHANGED yet the vaulted copy still
reproduces; a deleted input (temp purge) still reproduces from the vault; a tampered blob -> CORRUPT and
NOT-RUNNABLE; an over-cap input is not copied and a wrong sealed number -> DRIFTED; re-seal and path escape refused.
Planted 5, caught 5 (live hash ignored, corrupt blob used, overwrite allowed, tolerance ignored, '..' allowed).

## Limits
It seals files, not the interpreter or installed packages; a DRIFTED with SAME inputs points at code/environment.

## Provenance
- skill-foundry dry run 2026-10-16: `receipt-vault: PASSES ALL GATES` (finder top hit reproduce-before-rejudge norm 0.24 vs 0.6; metaphor BUILD; no collision).
- Concrete use: seal the resolver/prediction/thintail cache inputs behind entity_resolver.py's 29 labels so the receipt survives a scratch purge.
