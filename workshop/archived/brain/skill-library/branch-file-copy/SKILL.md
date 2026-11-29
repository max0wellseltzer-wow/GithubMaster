---
name: branch-file-copy
description: "Land only part of a branch by copying named files or folders from a commit byte for byte (raw blobs, CRLF and binary kept), refusing the whole run if any target already exists with different bytes, and proving each written file's blob id equals the branch's. Use this whenever only some files of a cloud or wip branch may land, when the guard blocks `git checkout <rev> -- paths`, when a merge would fork chains or drag a huge history into main, when Max approves part of a branch, or when you are about to write a one-off 'copy these files from the branch' script."
---
# branch-file-copy

## The problem
Partial landings kept needing the same hand-made script. In session d7d9593f, `land_c4.py` wrote three files from
cloud commit 54932b7 "byte for byte, refusing to overwrite", with `git hash-object` as proof. On 2026-10-15/16 the
same shape came back: 20 landing receipts were checked for blob equality by hand, `plans/beyond_the_plan` and
`tv_blend_v3_raw` were brought over through `git archive`, and Max approved only part of the d70-retire branch.
`git checkout <rev> -- path` is blocked by the workspace guard, `git show rev:path > path` in PowerShell 5.1
re-encodes the bytes (UTF-16 / CRLF), and a merge brings history and chains you did not want.

## Procedure
1. Decide what may land (merge-cloud-branch / landing-inbox / Max's words). Name the paths; prefer explicit
   files over whole folders.
2. Dry run: `python branch_copy.py --repo <repo> <rev> <paths...> --dry-run` and read the list.
3. If it REFUSES because a target differs, stop: that file exists on main with other content, so this is a merge
   question, not a copy. Never delete the target to make the copy go through.
4. Run it for real; every written line must say BLOB_MATCH (exit 3 otherwise).
5. `git add` the files by name and commit with the source in the message: "copied from <branch> @ <sha>:
   <paths> (byte-identical, branch-file-copy)". The branch itself is not merged: archive it per
   never-delete-branches / archive-without-bloat if it should go.
6. Run the project's targeted tests for what you copied; register tests in tests.json (land-a-change).

## Usage
```
python branch_copy.py --repo C:\Autotrade 54932b7 experiments/active_rsi_np_review.py plans/proposals --exclude "*.log"
BLOB_MATCH 1234 bytes 3f9c2a1b0d experiments/active_rsi_np_review.py
BLOB_MATCH 880 bytes  a1b2c3d4e5 plans/proposals/CLOUD_BRAHMAGUPTA_LEFTOVERS_2026-10-12.md
2 file(s) from 54932b7
REFUSED refusing to overwrite (nothing written): keep.txt         # exit 1
python branch_copy.py --selftest
```
`--dest DIR` writes into a scratch folder instead of the repo's top level. Exit: 0 ok, 1 refused, 2 bad args,
3 blob mismatch.

## Proof
`--selftest`: 10 checks on a throwaway git repo (dry run writes nothing, folder expansion + exclude, BLOB_MATCH,
CRLF and binary bytes exact, identical target reported SAME, a differing target refuses the whole run and writes
nothing, a missing path refuses, `--dest`, main's history untouched). Planted 4, caught 4 (overwrite check
removed - caught by the `open(..., "xb")` backstop; text-mode write; exclude ignored; dry run writing).

Pairs with merge-cloud-branch (decide first), landing-inbox (what a paste said may land), archive-without-bloat
(copy small files, tag the rest), guard-respect (why not `git checkout -- paths`), windows-gotchas (PowerShell `>`
re-encodes bytes), land-a-change.
