---
name: hook-demand-triage
description: Sort a Stop hook's "push N unpushed commits / no remote branch" or "commit the uncommitted changes" demand into what is really owed before obeying it - each branch checked against `git ls-remote` and the `origin/<b>` ref the hook really reads (IN_SYNC, ALREADY_ON_REMOTE with the refspec / fetch / `git branch -u` fix when that ref is missing or stale, EMPTY_BRANCH, REAL_UNPUSHED n, REMOTE_MOVED "fetch first" when a stale or single-branch clone cannot prove the count) and each dirty path against the claims of the agents that may still be editing it (RUNNING_AGENT, FINISHED_AGENT_UNCOMMITTED, MINE_DONE with an exact `git add <paths>`, CHAIN_APPEND, CHAIN_EDITED for an edited, truncated, deleted, renamed-away or staged-edited chain, ORPHAN, UNCLAIMED_DELETED, UNTRACKED_SCRATCH), plus a one-paragraph reply for the hook. Use whenever a Stop hook, tree-status or a "close what is open" pass demands a push or a commit while background agents or workflows may still be editing, and run it before pushing or committing anything just to quiet the hook (on 2026-11-07 the hook fired 5 times: once for a GT321 commit that really was unpushed, once more for the same commit right after `git push -u` had put it on GitHub - the clone's single-branch refspec left no tracking ref - and three times for uncommitted files, the last two while build agents were still editing them). Pairs with peer-handoff (owner_check, orphan tree claim), tree-status, stop-hook-letthrough-tally, uncommitted-record-sentinel and history-depth-gate.
---

# hook-demand-triage

**A Stop hook counts. It does not know who is still working.** The real one (`/root/.claude/stop-hook-git-check.sh`)
counts `git rev-list origin/<b>..HEAD` when the remote-tracking ref `origin/<b>` exists in this clone ("N unpushed
commit(s) on branch"), and `origin/HEAD..HEAD` when it does not ("... and no remote branch"). It reads that local
ref, not the upstream setting and not GitHub (`HEAD --not --remotes` is only the scope of its commit-signing check).
It also counts every dirty file as yours. In a session that runs agents in the background, obeying it
does real harm. You push an empty copy of the default branch, or you commit another agent's half-finished edit
under your own subject. That commit takes the card's landing record, which `card_audit.py` reads from the subject.

## The incident (cloud session 012R3CnZ, 2026-11-07, transcript 46ca379e)

- **08:59:21Z, a true alarm.** "Branch 'claude/serene-brown-msrm19' has 1 unpushed commit(s) and no remote branch"
  (tv-tests). It was right: the GT321 commit `20ee1cf` was only local. The session ran
  `git push -u origin claude/serene-brown-msrm19` (08:59:25Z) and got `* [new branch]` (08:59:29Z).
- **09:00:02Z, a false alarm the push itself caused.** The same words again. The clone was shallow and
  single-branch, so its fetch refspec mapped only `master`. `push -u` therefore created no
  `refs/remotes/origin/claude/serene-brown-msrm19`, and `@{u}` still resolved to nothing (09:00:06Z:
  `upstream=NONE`). `git ls-remote` (09:00:13Z) printed `20ee1cf11bf8...`. `git branch -u` failed with "upstream
  branch ... does not exist" (09:00:23Z) and worked once the wildcard refspec was set and fetched (09:00:29Z). At
  09:00:36Z the session wrote: "the GT321 commit was already there ... this clone wasn't tracking the remote
  branch". Obeying this second fire would have been a no-op push; the danger is the general shape, where the hook
  counts against `@{u}` and not against GitHub.
- **Same check, AutoTradeGIT.** That repo's `claude/serene-brown-msrm19` had no remote branch. It pointed at the
  same commit as the default branch and held no work, so pushing it would only have added an empty copy. The session
  left it unpushed.
- **08:30:21Z, 09:35:30Z and 09:35:47Z.** "There are uncommitted changes ... commit and push". At 09:35:39Z the
  session refused, naming `plans/card_audit.py` and `harness/impostors.py` (GT325). The next look (09:35:49Z) added
  `harness/confirm_route.py`. Two finished commits were pushed (GT322 `f67fc60`, GT323 `01f33d3`). The three files
  were left alone.
- **The refusal was right, but its reason was a guess.** At 09:35:39Z the session said build agents were editing
  `plans/card_audit.py` (root repo) and `harness/impostors.py` (tv-tests, GT325). Nothing was written down that said
  which agent held which file.
  `phase3_results.json` lists no card whose files include `plans/card_audit.py`: GT331 changed
  `plans/phase_check.py`. At 11:12:15Z, after every phase-3 build had finished, the file was still dirty, and it was
  left out again as "in-progress". A claims file turns that guess into a lookup, and a file nobody claims becomes
  ORPHAN instead of a label someone remembered.

## How

1. When the orchestrator launches each agent, it writes a claims file:
   `{"build:GT325": {"globs": ["harness/impostors.py", "harness/confirm_route.py"], "started_utc": "...", "done": false}}`.
   It sets `done` when the agent reports. Without a claims file, `--workflow` parses the script. A `GROUPS` entry's
   `files:` list becomes `fix:<group>`. A `CARDS` list plus `--plan` becomes `build:<id>`, with paths taken from the
   card's `- repo:` line.
2. When the hook fires, run the tool before doing anything else. Then:
   - **ALREADY_ON_REMOTE**: run the printed fix lines. They only change config, fetch and set tracking. Do not push.
   - **EMPTY_BRANCH**: do not push.
   - **REAL_UNPUSHED n**: push after the project's checks.
   - **REMOTE_MOVED**: run the printed fetch, then run the tool again. It never guesses a count it cannot prove:
     in a stale clone, or a single-branch clone of a repo with other branches, a remote head may already hold the
     commits (a stale clone's branch sitting on the old master tip used to read "REAL_UNPUSHED 2").
3. Dirty paths:
   - **RUNNING_AGENT**: leave it, and answer the hook with the printed paragraph.
   - **MINE_DONE**: stage exactly the printed `git add <paths>`.
   - **FINISHED_AGENT_UNCOMMITTED**: report it to the orchestrator. It is a real gap: the agent said done and
     committed nothing.
   - **ORPHAN** / **UNCLAIMED_DELETED**: follow peer-handoff item 10. Make the printed backup first (it goes under
     `--backup-dir`; pass your scratchpad), then ask every ListAgents session. Max decides. A deleted file has no
     age, so it is never ORPHAN by the clock.
   - **CHAIN_EDITED** / **CHAIN_UNVERIFIED**: stop (limit 5). The fix is a new entry, never a commit of the edit.

## The tool: `hook_demand_triage.py`, stdlib + git CLI, read-only, selftest 35/35

```
python hook_demand_triage.py --repo /home/user/Autotrade --repo tv-tests=/home/user/autotrade-tv-tests \
    --claims claims.json --me coordinator --backup-dir "$SCRATCHPAD"   # table + fixes + `git add` + hook reply
python hook_demand_triage.py --repo . --workflow saved_prompts/originals/workflows/phase3-close-wf_dfad1cac-a61.js \
    --plan plans/PLANactive.md --done build:GT321 --me coordinator
python hook_demand_triage.py --repo . --claims claims.json --reply-only     # only the paragraph for the hook
python hook_demand_triage.py --selftest                                     # --json for machine output
```

- **Branches.** The local head is compared with `git ls-remote origin refs/heads/<b>`, never with `@{upstream}`.
  - IN_SYNC: the remote branch is the head AND this clone's `refs/remotes/origin/<b>` is the head, so the hook is
    quiet too. If the upstream setting differs, a `git branch -u` line is added; it does not change the verdict.
  - ALREADY_ON_REMOTE: the remote branch is the head, but `origin/<b>` is missing (narrow refspec, or a branch cut
    from `origin/master` and pushed without `-u`, whose upstream is still `origin/master`) or stale (pushed from
    another clone). The hook still says unpushed. The fix lines add the refspec when it is narrow, fetch the branch,
    and set `-u` when the upstream is not `origin/<b>`.
  - EMPTY_BRANCH: no remote branch, and the tip equals the remote default HEAD or is already inside a remote branch
    (a remote head this clone holds, or this clone's tracking ref of a branch the remote still has).
  - REAL_UNPUSHED n: n counts the commits past all of those, and only when every remote head is a commit this clone
    holds. Otherwise the status is REMOTE_MOVED with "up to n" and a printed fetch. In a shallow clone n is a lower
    bound, and the output says so. A diverged remote is named as diverged, with "never force" (limit 7).
  - A tracking ref of a branch deleted on the remote is not counted: its commits may be gone.
- **Ownership.** peer-handoff's `owner_check.who_owns` decides, so the most specific glob wins. Its `*` crosses
  folders, as fnmatch does. When two claims have the same glob, the running claim wins, then the later-started one.
  A glob can be repo-relative, absolute, or `name:glob`. A RUNNING_AGENT file written before its claim's
  `started_utc` gets a note saying the claim may not explain it.
- **Chains.** Both copies a commit could record are held against HEAD's lines, ignoring CRLF: the disk copy and
  the index copy (`git show :path`, what a plain `git commit` takes). If HEAD's lines are a prefix of both, the
  status is CHAIN_APPEND +n. A changed or truncated line in either copy, or a deletion on disk or in the index, is
  CHAIN_EDITED. A staged `git mv` of a tracked chain (porcelain `R`, to a chain name or any other) is CHAIN_EDITED on
  the old path, since the chain is gone from the index there. An unreadable index copy (unmerged) is CHAIN_UNVERIFIED. Both exit 2. A staged edit under a disk
  copy that only appends (`[MM]`) used to read CHAIN_APPEND +1; a deleted chain used to read UNCLAIMED_RECENT.
- **Backups.** ORPHAN and UNCLAIMED_DELETED rows print a backup line into `--backup-dir/orphan_<stamp>/`, one
  file per path (a tracked file's `git diff HEAD` patch, an untracked file's `cp --parents` copy), never into the
  tree being triaged (peer-handoff 10(d)). A `--backup-dir` inside a triaged repo gets a WARNING line.
- **Exit codes.** 0, or 2 on CHAIN_EDITED or CHAIN_UNVERIFIED. A failed selftest exits 1.
- **Selftest.** It uses temp bare remotes for tv-tests and the root repo, a full clone A, and clone B made with
  `--depth 1 --single-branch` (as tv-tests was). "The hook's count" below is the real script's formula
  (`origin/<b>..HEAD`, else `origin/HEAD..HEAD`). It replays the two fires in order, in one clone:
  - 08:59:21Z: B commits the real GT321 subject on `claude/serene-brown-msrm19`. The hook's count says 1, and the
    tool says REAL_UNPUSHED 1. That fire was true.
  - B runs `git push -u` under its narrow refspec. 09:00:02Z: the hook still says 1 and `@{u}` resolves to nothing.
    The tool says ALREADY_ON_REMOTE at the GT321 sha. After its printed fix, IN_SYNC and the hook's count is 0.
  - Case A: a `--single-branch` clone cuts `feat` from `origin/master` (so `@{u}` is `origin/master`) and pushes it
    without `-u`. The hook says 1; the tool says ALREADY_ON_REMOTE (it used to say IN_SYNC), and after its fix IN_SYNC
    with a hook count of 0.
  - A branch equal to master gives EMPTY_BRANCH. One more local commit gives REAL_UNPUSHED 1.
  - A stale full clone C: the remote master moves on. C's branch at the old master tip gives EMPTY_BRANCH (it read
    REAL_UNPUSHED before the fix). One commit on top gives REMOTE_MOVED with a fetch line and no count; after the
    fetch, REAL_UNPUSHED 1.
  - Case B: in C, the remote branch X is at HEAD but `origin/X` is one commit behind. The hook says 1; the tool says
    ALREADY_ON_REMOTE with a fetch line (it used to say IN_SYNC), and after the fetch IN_SYNC with a count of 0.
  - When `/root/.claude/stop-hook-git-check.sh`, `jq` and `bash` are present, the real hook is run (with git's global
    and system config shut out) at the 7 replayed points above and must agree with the modelled count. Otherwise
    the selftest prints a SKIP line and counts 34, not 35.
  - 09:35Z, two repos as in the record: in tv-tests, `harness/impostors.py` and `harness/confirm_route.py` are
    claimed by running `build:GT325`, so they are RUNNING_AGENT and no `git add` is printed for them.
    `confirm_route.py` is also claimed by the done `build:GT321`; the running GT325 wins. In the root repo,
    `plans/card_audit.py` is claimed by no card (running `build:GT331` claims only `plans/phase_check.py`), so it is
    UNCLAIMED_RECENT, and the hook reply does not name it. At 11:12Z (97 minutes on, every build done) it is ORPHAN
    with a backup line.
  - `notes.md` is claimed by me. A broader `*.md` belongs to another agent, but MINE_DONE wins and prints
    `git add notes.md`.
  - Marking GT325 done gives FINISHED_AGENT_UNCOMMITTED. A chain with one appended line gives CHAIN_APPEND +1, and an
    edited line 2 gives CHAIN_EDITED with exit 2. A staged edit under an appended disk copy (`[MM]`) and a deleted
    chain (`[ D]`) each give CHAIN_EDITED with exit 2. A 2-hour-old unclaimed tracked file and an untracked one give
    ORPHAN, with both backup lines under `--backup-dir`; a backup dir inside the repo gets a WARNING. A deleted
    unclaimed file gives UNCLAIMED_DELETED with a backup line. `pytest_run.log` gives UNTRACKED_SCRATCH.
  - Case C: a staged `git mv` of the chain to `renamed.chain.jsonl`, and to `h.bak`, each give CHAIN_EDITED on the
    old path with exit 2 (they used to read CHAIN_APPEND +n and UNCLAIMED_RECENT, exit 0).
  - The real GROUPS and GT325 `- repo:` texts parse into claims.
  - No output ever contains `-A`.
  - Planted bugs, each caught with exit 1 (re-run 2026-11-07 against the 35-check selftest): ALREADY_ON_REMOTE
    relabelled IN_SYNC (32/35); IN_SYNC decided by `@{upstream}` again (31/35); tracking refs not counted, the
    "fetch first" gate removed, the index copy not checked, UNCLAIMED_DELETED switched off (34/35 each); the rename's
    old path ignored (33/35); backups written to the current directory (32/35); the deleted-chain check removed
    (the selftest crashes, exit 1).
- **Live run (11:5xZ).** With a claims file, the root tree's 13 untracked skill files from the skill-mining agents
  show as RUNNING_AGENT, and this skill's own file shows as MINE_DONE with its exact `git add`. Without one, all 14
  show as UNCLAIMED_RECENT.

## What it does NOT do

- **It never pushes, commits, stages, fetches or edits.** The selftest runs its own printed fix, and only inside its
  temp dir. `git ls-remote` is its only network call.
- **It does not write the claims file.** The orchestrator does, at launch. A claim is only as true as its writer.
  Globs parsed from a workflow over-claim on purpose: a path mentioned in prose counts as claimed, so the error
  leans toward "leave it".
- **It does not judge whether an agent is really alive.** `done: false` is taken as running. Check ListAgents or the
  workflow's status before you act on a claim that is hours old.
- **It is not the Stop hook.** It answers the hook. stop-hook-letthrough-tally audits the hook's exits. A `--hook`
  mode of tree-status could call `report()` later, but that is separate work, and tree-status is unchanged.
- **It does not fetch for you.** REMOTE_MOVED prints the fetch; you run it. In a single-branch clone of a repo with
  other branches (tv-tests has 12 remote heads today), even the true 08:59:21Z state reads REMOTE_MOVED until that
  fetch, because a branch it lacks could hold the commit. That is the price of never printing an unproven count.
- **It does not judge history depth.** A shallow clone's REAL_UNPUSHED is a lower bound. history-depth-gate makes the
  clone FULL (the same refspec diagnosis). uncommitted-record-sentinel covers chains that were never committed,
  across refs.
