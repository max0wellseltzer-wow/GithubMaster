---
name: archive-without-bloat
description: "Keep big history off main when only a few files of a branch are wanted - measure the bytes a merge would add to main's ancestry (every blob reachable from the branch and not from main, including files deleted at its tip) against the size of the files you actually keep, and when it is too big plan the alternative - copy the small files byte for byte, push an annotated archive tag for the rest, and append one PLAN_VERSIONS-style index row saying where every version lives. Use this whenever a branch carries raw dumps, transcripts, data or large binaries, when someone proposes merging a branch 'for the plans', before deleting a branch with history worth keeping, or when asked where an old plan version lives."
---
# archive-without-bloat

## The problem
On 2026-10-15/16 the plan-v3-raw branch held the plan files Max wanted on main plus raw material worth keeping but
far too big for main: a merge would have put about 435 MB into main's ancestry for good (every clone, every cloud
session, every CI checkout downloads it; deleting the files later does not shrink history). It was solved by hand:
the small files were copied (not merged), `plans/beyond_the_plan` and `tv_blend_v3_raw` were brought over with
`git archive`, the rest kept on an archive tag, and a PLAN_VERSIONS-style index written so a new session can find
any version. The number that decides it is "bytes added to main's history", which `git diff --stat` does not show.

## Procedure
1. `git fetch`, then measure: `python archive_plan.py --repo <repo> --branch origin/<branch> --base origin/main
   --keep <file-or-dir> ... --limit-mb 5`
2. MERGE-OK (exit 0): a normal merge is fine; use landing-inbox / merge-cloud-branch.
3. COPY+TAG (exit 3): run the printed steps in order, checking each exit code:
   a. branch-file-copy for the keep paths (byte-identical, refuses to overwrite), commit "copied from <branch> @ sha";
   b. the annotated `archive/<name>` tag at the branch head, `git push origin archive/<name>`;
   c. the `ls-remote` check must print the branch head sha - only then is the archive safe;
   d. append the index row: `--index plans/PLAN_VERSIONS.md --write-index` (it refuses a second row for one tag).
4. The branch itself may then be deleted under the D157 rule (archive tag + sha check first) - say so, do not
   assume it.
5. Report: bytes avoided, what was copied, the tag and sha, and the index row.

## Usage
```
python archive_plan.py --repo C:\Autotrade --branch origin/claude/plan-v3-raw --base origin/main ^
       --keep plans/PLAN_v3.md --keep plans/beyond_the_plan --name plan-v3-raw --limit-mb 5
COPY+TAG: merging origin/claude/plan-v3-raw adds 12 commits / 435.20 MB of history to origin/main; the files you
keep are 0.08 MB (limit 5.0 MB)
  python branch_copy.py --repo <repo> 1a2b3c4d5e6f plans/PLAN_v3.md plans/beyond_the_plan
  git tag -a archive/plan-v3-raw <sha> -m "archive of origin/claude/plan-v3-raw (12 commits, 435.20 MB); ..."
  git push origin archive/plan-v3-raw
  git ls-remote origin refs/tags/archive/plan-v3-raw^{}     # must print <sha>
index row:
  | plan-v3-raw | origin/claude/plan-v3-raw | archive/plan-v3-raw @ 1a2b3c4d5 | 12 commits, 435.20 MB | ... |
python archive_plan.py --selftest
```
Read-only except `--write-index`. Exit 0 MERGE-OK, 3 COPY+TAG planned, 1 index refused, 2 bad args.

## Proof
`--selftest`: 8 checks on a throwaway repo (300 KB of incompressible dumps, two deleted at the tip; a 90-byte plan
file): history counts deleted blobs, keep size exact, COPY+TAG commands, a small branch is MERGE-OK, nothing is
tagged or merged, the index row is appended once and a duplicate refused, CRLF kept, a missing keep path refused.
Planted 4, caught 3 on the first run: measuring the tip tree instead of the history survived because no file had
been deleted at the tip; the test now deletes two dumps, and the rerun caught 4 of 4.

Pairs with branch-file-copy (step a), landing-inbox, merge-cloud-branch, handoff-pack (where plan versions
live), tree-status, chain-fork-guard (chains never merge either).

## Before the delete: notice on #41, one cycle, and ask the remote again (added 2026-10-16)
2026-10-13T22:11 on the mailbox, great-brahmagupta: "the branch was archived and deleted by the PC, so my push
re-created it". A cloud session had not heard; the delete was invisible to it and its next push undid it. So step 4
gets three conditions: (1) post the branch name AND its archive tag on #41 (mailbox-post); (2) wait one cycle
(default 12 h, --wait-hours) with nobody naming the branch since; (3) just before deleting, ask the remote - not
your fetched refs - that the tag still points at the branch's current head.
```
python branch_delete_gate.py --repo C:\Autotrade --branch claude/great-brahmagupta-06l4mq --tag archive/claude/great-brahmagupta-06l4mq --comments comments.json --notice 6156277823
BRANCH claude/great-brahmagupta-06l4mq @ 5dec0466c on the remote now
HOLD   tag archive/claude/great-brahmagupta-06l4mq -> 54932b7ca but the branch is at 5dec0466c: the branch moved after it was archived (someone pushed) - re-archive or ask on #41
python branch_delete_gate.py --selftest      # 9 PASS lines (a temp bare repo, offline)
```
GO prints `git push origin --delete <branch>` and the ls-remote line that must then print nothing; it never runs
them. Exit 0 GO, 1 HOLD, 2 bad input, 3 already gone. That real run (2026-10-16, `git ls-remote` against GitHub,
read-only) is the incident still standing: the re-created branch is on the remote at 5dec046 (contained in main),
and its archive tag still names the older 54932b7 - re-tag or ask before any second delete.
Planted 5, caught 4 on the first run (a notice naming the branch but not the tag passed); one case added, 5 of 5.
