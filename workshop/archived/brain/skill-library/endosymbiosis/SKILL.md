---
name: endosymbiosis
description: Keep vendored code honest - pin a copied-in module with a provenance manifest (source, version, per-file sha256 with CRLF folded) and later run a three-way check of the vendored copy against that pin and an upstream copy, labelling every file PRISTINE, LOCAL-EDIT (we changed it), UPSTREAM-MOVED (they changed it), CONFLICT (both, differently), CONVERGED, LOCAL-ADDED, UPSTREAM-ADDED, LOCAL-MISSING or UPSTREAM-DROPPED, verdict CLEAN / DRIFTED / CONFLICT. Read-only, prints JSON. Use this whenever code from another repo, a cloud branch, a pip package or a skill folder is copied into a project, when Max asks "did we change the vendored copy?", "is upstream ahead of us?", "can we re-sync this?", or before overwriting a copied module with a newer version. Pairs with clone-check, skill-sync-audit and diff-patch.
---

# endosymbiosis

Catalogue name: `endosymbiosis` (#164, from nature/candidates.json: "the mitochondrion was once a free bacterium").

## The problem

CATALOG_JUDGED.md row 164 (2026-10-16) marks this UNBUILT: "vendor an external module with provenance, a version pin and upstream-divergence tracking". On 2026-10-15 Max ruled that the global skills are the source of truth and repo copies drift. The same thing happens to any vendored module. Once a module is copied in, nothing records where it came from or which side changed it. Re-syncing then silently overwrites local fixes or keeps stale bugs. A two-way diff cannot tell "we edited" from "they moved"; a pin taken at copy time can.

## Procedure

1. When you copy the module in, pin it: `python endosymbiosis.py manifest VENDORED_DIR --source URL --version 1.2.3 > PIN.json`. Keep PIN.json beside the vendored folder.
2. Later, check it: `python endosymbiosis.py check VENDORED_DIR PIN.json --upstream UPSTREAM_DIR`. Omit `--upstream` to see only local edits.
3. What to do with each label:
   - **UPSTREAM-MOVED**: safe to take.
   - **LOCAL-EDIT**: upstream your fix, or record it.
   - **CONFLICT**: a hand merge is needed (diff-patch).
   - **CONVERGED**: both sides made the same change.
4. After a re-sync, re-pin.

## Tool

```
python endosymbiosis.py manifest DIR --source S --version V > PIN.json
python endosymbiosis.py check DIR PIN.json [--upstream UP] [--json]
python endosymbiosis.py --selftest
```
Output (demo trees): `LOCAL-EDIT pkg/b.py`, `UPSTREAM-MOVED pkg/c.py`, `CONFLICT pkg/d.py`, `UPSTREAM-ADDED pkg/e.py`, `1 pristine of 5; VERDICT CONFLICT` (exit 2). Exit codes 0 CLEAN, 1 DRIFTED, 2 CONFLICT.

Selftest: 9 checks (clean tree, a CRLF-only change stays PRISTINE, LOCAL-EDIT, UPSTREAM-MOVED, CONFLICT, UPSTREAM-ADDED, pycache ignored, CONVERGED, LOCAL-MISSING). **Planted 1, caught 1.** Removing the CRLF fold failed the CRLF check.

## Limits

Files are compared by hash, not by content lines; use diff-patch for the hunks. A binary file (one with a NUL byte) is hashed raw.

Pairs with clone-check (proves a clone is faithful at one moment), skill-sync-audit (repo against global skills) and diff-patch.

## Provenance

`skill-foundry dry run 2026-10-16: endosymbiosis: PASSES ALL GATES`. Finder top hit: fugue-verifier, norm 0.29.
