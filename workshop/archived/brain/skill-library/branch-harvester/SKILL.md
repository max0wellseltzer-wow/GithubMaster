---
name: branch-harvester
description: For every branch not merged into main, blob-match each file it added or changed against main - ON_MAIN (same content at main's tip, or MOVED to another path), IN_HISTORY (main had this content once), DIFFERS (main has the path with other content) or MISSING - and give each branch HARVESTED or HAS_UNIQUE with counts, using git plumbing only (orphan branches included). Use this whenever Max asks which branches still hold anything, before archive-tag-and-delete of old branches, when a merge census says unmerged but the work may have landed by copy or cherry-pick, and before harvesting files from a wip or cloud branch. Also whenever Max asks about plans or work that never arrived from the cloud, "see if we missed any plans", a cloud session pushed without posting on the mailbox, or at session start with the Autotrade wrapper plans/silent_branches.py (mailbox NEVER ANNOUNCED check, ack file, one run per submodule).
---
# branch-harvester

## The problem
"Unmerged" in git means the commits are not ancestors of main, not that the work is missing. In this workspace work
reaches main by copy (branch-file-copy), by cherry-pick and by hand-landing, so most unmerged branches are already
harvested. The 2026-10-15/16 archive audit (deep mine D, item 7) classified branch files by blob against main by hand
to find the few that still held something. This is that classification as one read-only command.

## Procedure
1. Run it on the repo (main defaults to origin/main, then origin/master, main, master).
2. HARVESTED branches hold nothing main lacks: they are candidates for the D157 archive-tag-then-delete
   (landing-inbox's rule; deleting is a separate, explicit step).
3. For HAS_UNIQUE branches read the DIFFERS / MISSING rows (`--show all` for every row) and decide per file:
   land it (branch-file-copy), or record why not.
4. IN_HISTORY means main had exactly this content and moved on - usually superseded, check before reviving.

## Tool
```
python branch_harvester.py C:\Autotrade
  main = origin/main; 9 unmerged branch(es)
  HARVESTED  land/plant-bytecode  IN_HISTORY 1  ON_MAIN 2
  HAS_UNIQUE origin/claude/eager-cray-nof1xc  MISSING 1
  HAS_UNIQUE origin/wip/eager-cray-nof1xc/plan-v3-raw  DIFFERS 1  IN_HISTORY 2  MISSING 671  ON_MAIN 229
  HARVESTED  origin/wip/max-a1/inspiration-packet  ON_MAIN 1
  3 HARVESTED, 6 HAS_UNIQUE
python branch_harvester.py REPO --main main --branch wip/x --show all
python branch_harvester.py --selftest       # 11 PASS lines
```
Real run 2026-10-16 on C:\Autotrade: 11 s, 9 unmerged branches, 3 already fully harvested (rows above are real).
Exit 0 all harvested, 1 a branch has unique files, 2 bad arguments or git error.

## Autotrade wrapper: plans/silent_branches.py (added 2026-10-24)
In C:\Autotrade the first command is the repo's own wrapper, which adds what this tool lacks: whether the mailbox
(#41) ever named the branch, and an ack file of branches already reviewed.
```
gh issue view 41 --comments > <scratch>\mail41.txt
python plans/silent_branches.py --repo C:/Autotrade --mail <scratch>\mail41.txt          # plan-like files only
python plans/silent_branches.py --repo C:/Autotrade/tv-blend --mail <scratch>\mail41.txt --all-files
```
- It does not walk submodules: run it once per tv-* repo with `--repo` (search-submodules-too).
- NEVER ANNOUNCED = the landing inbox never saw it; land it or ack it. Without `--mail` it says "mailbox not read".
- `plans/silent_branches_ack.txt`: `<ref> <head sha prefix>  # why`, skipped only while the head still matches.
- Then this tool (`branch_harvester.py`) for the blob-level ON_MAIN / IN_HISTORY / DIFFERS / MISSING of a branch.
Why: on 2026-10-20 (session max-24, transcript L369-L529) three cloud branches had pushed THE_ONE_PLAN_v8_DETAILED,
the screen-skills spec and the effort-relief plan without a #41 post; they sat unlanded four days (PLAN.md §30).
The example in this skill's own Tool block above already showed `HAS_UNIQUE origin/claude/eager-cray-nof1xc
MISSING 1` on 10-16, and nobody acted on it. They were landed by cherry-picking the cloud commits with `-x` at their
original paths (L529), not copied into a side folder.

## Proof
Selftest 11/11 (cherry-picked change ON_MAIN, new file MISSING, fresh edit DIFFERS, superseded content IN_HISTORY,
same blob elsewhere = MOVED, deletion not unique, orphan branch compared against the empty tree, merged branch not
listed, exit codes, bad ref refused). Planted 6, caught 6 (`_work/p_branch.json`).

## Provenance
skill-foundry dry run 2026-10-16: `branch-harvester: PASSES ALL GATES (dry run - nothing created)` (top finder hit
archive-without-bloat norm 0.43). Source [REAL: deepmine/D_archives_branches/FINDINGS.md item 7].

Pairs with branch-file-copy (lands the files), landing-inbox (archive-tag then delete), branch-followup-scan and
scratch-landing-audit.
