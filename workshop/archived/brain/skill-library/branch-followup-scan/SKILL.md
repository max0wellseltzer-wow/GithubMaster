---
name: branch-followup-scan
description: "Before landing a branch, read what its own commit messages admit is unfinished ('E77 to write', 'tests not registered', 'NEEDS_MAX', 'TODO', 'pending', 'DO NOT LAND') and turn each into a checklist item - checking mechanically at the branch tip whether the erratum is now written and whether every test function the branch added is in tests.json, and keeping Max-only items open until he answers. Use this whenever you are about to merge or land a cloud, wip or peer branch, when a commit message lists follow-ups, when a landing report must say what is still open, or before telling Max a branch is ready."
---
# branch-followup-scan

## The problem
On 2026-10-15 the W3 branch (tv-screener, blocked null) "merged cleanly. It still needs its three tests registered
and its E77 erratum written, which its own commit message lists as not done yet." GT35's commit said
"(NEEDS_MAX)". Both were caught only because someone happened to read the log. A clean merge says nothing about
what the author knew was missing; the commit messages do, and they are cheap to read mechanically.

## Procedure
1. `git fetch`, then run the scan on the branch against the base you will land on:
   `python followup_scan.py --repo <repo> --branch origin/<branch> --base origin/master`
2. For each `[ ]` item:
   - ERRATUM OPEN: take a free id (decision-renumber's next_free_id.py; the drafted one may be taken) and write it in the landing commit.
   - TESTS OPEN: register the named test functions (one entry per parametrized case) and run
     `tests/test_tests_json.py` - land-a-change step 3.
   - MAX OPEN: do not land that part; put the question in a batched decision brief for Max. Close it only by quoting
     his words and their MAX_PROMPTS source.
   - MANUAL: read the line, do it or say in the report why it stays open.
3. Re-run after your follow-up commit; the mechanical items must flip to `[x]`.
4. The landing report lists every item and its final state (an open item is fine if it is stated, never silent).

## Usage
```
python followup_scan.py --repo C:\Autotrade\tv-screener --branch origin/wip/autotrade-f8/w3-blocked-null --base origin/master
[ ] TESTS    3f2a9c1d0 Three tests not registered yet; errata E77 to write.
      not in tests.json: tests/test_null.py::test_a, tests/test_null.py::test_b
[ ] ERRATUM  3f2a9c1d0 Three tests not registered yet; errata E77 to write.
      missing at tip: E77
[ ] MAX      3f2a9c1d0 GT35 threshold (NEEDS_MAX)
      only Max closes this; quote his words and source
3 follow-up(s), 3 OPEN - do not land until closed or Max says so          # exit 1
python followup_scan.py --selftest
```
`--json` for machine use. Exit 0 nothing open, 1 something open, 2 bad args. Read-only.

## Proof
`--selftest`: 10 checks on a throwaway git repo replaying W3 (two follow-ups on one line, E77 open then done,
unregistered tests named then registered, NEEDS_MAX stays open, a prose mention of E77 is not a definition, a
clean branch has no items, a TODO becomes a MANUAL item, CLI exit codes). Planted 4, caught 3 on the first run; the
survivor (MANUAL items dropped) had no test - one was added and the rerun caught 4 of 4.

Pairs with merge-cloud-branch, landing-inbox (runs this per branch), decision-renumber (next_free_id.py, the erratum id),
land-a-change (tests.json registration), plain-terms (the question for Max), question-not-ruling.

## Copies of landed work on other refs: dup_commits.py (candidate #69, added 2026-10-16)

Mining `git log --all` of root + 11 submodules (1,181 commits) found subjects that exist twice under different
hashes - rebased or cherry-picked copies left on other refs (d6ec970/f775d7c, c644371/d9b7046, 93e4b59/bd472af).
In MERGE_PLAN_2026-10-12, 55 branches were judged by hand; a branch whose commits are only copies of landed work
looks like open work until someone compares patches.

Tool: `dup_commits.py` goes beside followup_scan.py. It groups every non-merge commit on every ref by
`git patch-id --stable`: DUPLICATE (same patch, several hashes, each with the refs that carry it, LANDED or
ARCHIVE-COPY against `--landed`), SUBJECT-TWIN (same subject, different patch: amended or redone - read both), and per
branch how many of its own commits are archive copies vs really unlanded.
```
python dup_commits.py --repo C:\Autotrade --landed origin/main
DUPLICATE patch f590d9dfcc
   LANDED       555da7059 GT37: score_report deflates by the screens tried, ...  [land/d159, land/d160, ...]
   LANDED       f652a811f GT37: score_report deflates by the screens tried, ...  [..., main, wip/max-a1/plan-x18]
SUBJECT-TWIN SLOPplans: copies of every plan file, local and from the 10 unmerged b  63fd98902 cef958465
BRANCH land/plant-bytecode: 1 own commit(s), 1 archive copies of landed work, 0 unlanded
6 duplicate group(s), 1 subject twin(s)                       # exit 1; root repo run 2026-10-16, about 90 s
```
Use it before landing-inbox or a branch-delete pass: a branch with `0 unlanded` holds only copies (archive-tag
it per D157, then it may go); a branch with unlanded commits goes through the follow-up scan above. Read-only.
Proof: selftest 7/7 (a real cherry-pick onto a moved master, LANDED vs ARCHIVE-COPY, refs named, an amended
same-subject commit is a twin not a duplicate, per-branch counts, exit codes); planted 6, caught 6.
