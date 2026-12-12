---
name: diff-patch
description: Make a unified diff between two texts and apply unified diffs with a hand-written applier - exact context check per hunk, optional nearest-offset search when lines moved, a clear rejection naming the hunk, line and differing text on mismatch, correct "\ No newline at end of file" handling - plus a conflict check that says whether two patches against the same base touch overlapping or adjacent line ranges. Use this whenever Max wants to see exactly what changed between two versions of a file, config, prompt or data dump, ship or replay a change as a patch, apply a patch to a file that has drifted, check whether two sessions' edits to the same file collide before landing both, or asks "will these two changes conflict?" - and to apply a saved multi-file .patch whose target has moved on when `git apply` says patch failed (git apply whole, then per file, then an exact-block hunk engine reporting each hunk APPLIED, ALREADY, FAILED or AMBIGUOUS and printing failed hunks for hand application), when a patch from a scratch clone, cloud session or earlier turn will not apply to the live tree, when part of a patch already landed, or before applying hunks by hand from a diff. Pairs with edit-distance, safe-bulk-edit, content-store, clone-check, merkle-tree and conserve-check.
---

# diff-patch

A diff lists the lines to delete and add, wrapped in a few unchanged context lines; a patch applier finds that context in the target file and swaps the lines. The applier here is strict by default: the context must match exactly at the stated line, and if the file has drifted you opt in to searching nearby offsets. Anything else is rejected with a message saying which hunk failed and what the file actually had, never half-applied. The conflict check compares which base lines each patch really changes (context excluded) and flags overlaps, counting adjacent edits as a conflict the way git does.

## The tool (ships with this skill)

`diffpatch.py` - pure stdlib, selftest 7/7:

```
from diffpatch import diff, apply, parse, conflicts, PatchError
p = diff(old_text, new_text)              # "" when identical
new = apply(old_text, p)                  # exact; PatchError on any mismatch
new = apply(drifted_text, p, max_offset=50)   # nearest shift within +-50 lines per hunk
conflicts(p1, p2)                         # [(i, j, base_range1, base_range2)]; [] = safe to apply both
python diffpatch.py --selftest
python diffpatch.py diff OLD NEW > change.patch
python diffpatch.py apply FILE change.patch [--max-offset N] [-o OUT]   # exit 1 + REJECTED: ... on mismatch
python diffpatch.py conflicts p1.patch p2.patch                         # exit 1 when they collide
```

- Lines split on `\n` only, so `\r` (CRLF files) stays inside the line and round-trips.
- `max_offset=0` (default) is strict; offset search goes nearest-first and never before the previous hunk's end, and later hunks inherit the drift found for earlier ones.
- Malformed input (bad `@@` header, counts that do not match the body, unknown line prefix, stray lines between hunks) raises `PatchError`; non-str input raises `TypeError`.

## Uses and limits

Use it to review changes between dated snapshots, to replay a change onto a clone, and as a pre-landing collision check when two sessions edit the same file. Limits: single-file patches only (multi-file `diff --git` streams are rejected, split them first); no GNU-style fuzz that drops context lines - a changed context line is always a rejection; `conflicts` only knows line ranges, so two non-overlapping edits can still be semantically incompatible, and two edits within 3 lines may not conflict here yet still fail to apply on top of each other because each patch's context contains the other's change - apply sequentially and let the applier be the final judge.

## Stale multi-file .patch from git (merged from stale-patch-apply)

diffpatch.py is single-file; `patch_apply.py` takes a saved multi-file git patch whose target moved on (2026-10-15
"error - patch failed - tv_core/paths.py:4", then again on tests.json:2020). It tries whole-patch `git apply`, then git
per file, then an exact-block hunk engine (a hunk's old lines must occur exactly once; CRLF-safe; nothing guessed), and
reports every hunk as APPLIED, ALREADY, FAILED or AMBIGUOUS, printing the failed hunks for hand application.
1. Dry run (writes nothing): `python patch_apply.py --repo <repo> <patch>`. Per file: `via git` or `via hunks`.
2. For each FAILED / AMBIGUOUS hunk, decide by reading the current file. tests.json hunks are better redone by
   registering the tests again (land-a-change step 3) than by patching JSON.
3. `--apply`, then hand-apply the printed hunks (Edit tool or safe-bulk-edit's exact_patch.py), and rerun the dry run:
   it must end `0 hunk(s) need a hand`. Run the targeted tests; say which hunks were hand-applied.
```
python patch_apply.py --repo C:\Autotrade\tv-core saved.patch            # dry run; exit 1 if a hunk needs a hand
python patch_apply.py --repo C:\Autotrade\tv-core saved.patch --apply    # exit 0 all applied/already, 2 bad args
python patch_apply.py --selftest                                         # 10 checks, throwaway git repo
```
Finding while building: git 2.56 applies an LF patch to a CRLF file by itself, so content drift, not CRLF, is what breaks
a patch. Planted 5, caught 5.
