---
name: landing-inbox
description: Turn the mailbox's landing requests (issue 41 - READY TO LAND, heads, supersedes) into one ordered landing queue - the newest posted head per branch, the older heads it supersedes, who asked and when, what git says about that head now (MATCH, MOVED +n, REWRITTEN, GONE, UNKNOWN-SHA), branches already contained in main dropped as IN BASE, posts that say LANDED dropped, and the check each landing needs. Read-only. Use this whenever a PC session starts, before any merge wave, when someone asks what is waiting to land, which head is current, did that branch already land, or when cloud sessions have re-posted their heads. Also (formerly packet-claim-verify) - "Check what pasted cloud packets, work orders or mailbox posts claim about branches against git now". Also (formerly batch-branch-merge) - "Land many branches in one pass".
---
# landing-inbox

## The problem
Layer 8 of the 2026-10-16 mining read all 97 comments on the mailbox (issue 41, 10-11 to 10-15): about 30 NEEDS
lines ask "a PC session to land N branches", and the requests pile up and get superseded. bold-lamport re-posted its
heads five times (b285ef6/e75a826 -> 5033c2b/750b167 -> 007c31b/ca3db16 -> 26516a8/22bc689 -> 44f234f), each
"supersedes" the last, and the PC rebuilt the picture by hand into MERGE_PLAN_2026-10-12 over 55 branches. Landing
a superseded head is a revert; re-checking every head by eye costs hours per wave. mailbox-post's `mailbox_claims.py`
answers "who holds which job"; this answers "what is waiting to land, at which head".

## Procedure
1. Save the comments (read-only): `gh api --paginate "repos/<owner>/<repo>/issues/41/comments?per_page=100" > comments.json`
2. `git fetch` in the root and in each project you land into (your own fetch, before the run; the tool never fetches).
3. Run with one `--repo` per repository; read the queue top-down (oldest request first).
4. Per line: MATCH -> land it with merge-cloud-branch / landing-inbox and the printed check. MOVED +n -> read
   the n new commits first (the poster may not know). REWRITTEN -> the head was force-pushed: ask on #41 before
   landing anything. GONE -> deleted or renamed: look for an archive tag. `@ ?` -> the post named no head: ask.
5. DONE lines need nothing; a LANDED post with no IN BASE line means the poster said so but git was not asked
   (run with that repo). Before acting on a paste rather than #41, use landing-inbox.

## Usage
```
python landing_inbox.py comments.json                      # parse only
python landing_inbox.py comments.json --repo C:\Autotrade --repo C:\Autotrade\tv-screener [--base origin/main] [--ls-remote]
LANDING QUEUE (7 branches, oldest request first)
 1. claude/data-pools-2026-10-10 @ 24be4ce  [GONE (not on any given repo's remote)]
    asked by cloud/b52a5c1e (...) at 2026-10-12T06:21  https://github.com/.../issues/41#issuecomment-...
 6. wip/eager-cray-nof1xc/tv-blend @ 6d2e202b  [GONE ...]
    supersedes dc3e48b (2026-10-12T21:31)
DONE (23): not in the queue
  IN BASE claude/bold-lamport-fhl0e6 @ 44f234f63 (contained in origin/main of Autotrade)
python landing_inbox.py --selftest                         # 14 PASS lines (temp git repos, offline, fixed commit dates)
```
Heads come from remote-tracking refs (`--ls-remote` asks the server). Base: `--base`, else origin/main, else
origin/master, per repo. IN BASE needs the current head AND the posted head on the base. Parsing limits: a sha
belongs to the branch before it on the same line; a sha right after from/onto/base/supersedes is skipped; the FROM
line is ignored (it names the sender's branch); read the comment before acting on anything odd. E-mail-shaped text
is redacted. Exit 0 (it is a report, not a gate).

## Evidence
Real run 2026-10-16 on the 97 saved comments: 30 branches named in landing requests - 26 open by the posts alone,
4 said LANDED; bold-lamport's line lists its 5 superseded heads. With the root, tv-screener, tv-blend and tv-core
(local refs, not fetched for the run): 19 IN BASE, 4 LANDED, 7 GONE, 0 left to land - the 10-12 to 10-15 waves
landed or archived everything that was asked. Took about 7 s.
Planted 8, caught 6 on the first run (a branch re-requested after it landed, and e-mail redaction, survived); the
selftest gained those two cases and the rerun caught 8 of 8 (FROM line skip, from/supersedes skip, NOT landed,
LANDED-before-request, posted-head-in-base guard, MOVED vs REWRITTEN, redaction, time sort).
skill-health then caught a flaky selftest: a random commit whose 7-char short sha was all digits was rejected as
"not a sha". Fixed twice: all-digit tokens of 7-9 characters now count (a 10-digit run is a comment id), and the
selftest pins commit dates so its shas are the same on every run.

Pairs with mailbox-post (claims), landing-inbox (pasted packets), landing-inbox, merge-cloud-branch,
land-a-change, writer-pen (claim the pen before landing the queue).

## check pasted branch, sha and decision-number claims against git before acting (merged from packet-claim-verify)

### The problem
On 2026-10-15 Max pasted thirteen cloud packets in a row. The cloud said context-v4 was "plans/ only", but "the
diff also brings ... WEEKLY_SHEET.md and a brace/ folder"; an AskUserQuestion about it was rejected so Max could
clarify, the pastes were triaged by hand into a "State now" table, and Max answered "newest instruction wins". A
later paste said "DO NOT LAND d70-retire", and Max then approved part of it. Pastes are snapshots: heads move,
branches get force-pushed or deleted, scopes are wishes, and decision numbers in a paste may already be taken. The
check is mechanical; only the conflicts that need Max's authority should reach him.

### Procedure
1. Save each paste verbatim to a file in the scratchpad, in the order Max sent them (or one file with a
   separator line and `--split`). Archive the prompts as usual; this tool only reads them.
2. `git fetch --prune` in the repo the pastes talk about (root and each submodule they name), then:
   `python packet_check.py --repo <repo> p1.txt p2.txt ... --base origin/main`
3. Read the table. MATCH / IN SCOPE / FREE need nothing. MOVED: re-read the new commits before acting on the paste.
   GONE: the branch is deleted or renamed - look for an archive tag. MERGED: the paste is history.
4. Orders: the newest paste's order for a branch is the one in force; say which older ones it overrides.
5. NEEDS MAX: put every line in ONE batched brief (plain terms, one question per line, your recommendation first).
   Do not land a HOLD branch or an out-of-scope file on your own reading of the paste. Partial approval -> land the
   approved files with branch-file-copy.

### Usage
```
python packet_check.py --repo C:\Autotrade paste01.txt paste02.txt --base origin/main
where                claim                              state now
paste 1 line 2       claude/context-v4 @ 1a2b3c4        MOVED: head now 5d6e7f8 (+1 since the paste)
paste 1 line 2       claude/context-v4 scope plans/     OUT OF SCOPE: WEEKLY_SHEET.md, brace/notes.md
paste 2 line 2       claude/d70-retire order HOLD       not merged
paste 2 line 3       claims D159                        TAKEN on base
orders (newest instruction wins):
  claude/d70-retire: HOLD from paste 2 line 2; overrides LAND (paste 1 line 3)
NEEDS MAX (3):
  - claude/context-v4: claimed 'plans/ only' in paste 1 line 2, also changes 2 other path(s)
  ...                                                                         # exit 1
python packet_check.py --selftest
```

### Proof
`--selftest`: 10 checks on a throwaway repo replaying the 10-15 shapes (moved head, plans/-only claim violated by
WEEKLY_SHEET.md, LAND then DO NOT LAND, a merged branch, a force-pushed head, a deleted branch, D159 taken and D160
free, the NEEDS MAX list, `--split`, CLI exit code). Planted 5, caught 5 (oldest order wins, scope check off,
rewritten treated as moved, unknown branches ignored, every id called free). Found while building: the first claim
regex took only the first id after "takes" ("takes D159 and D160" lost D160); fixed and tested.

Built as a NEW skill rather than a section of merge-cloud-branch (its own trigger: a paste, not a branch); the
parent gets a See-also patch. Pairs with merge-cloud-branch, landing-inbox, branch-file-copy (partial
approval), decision-renumber (next_free_id.py), question-not-ruling (a paste's wording is not Max's ruling), plain-terms, mailbox-post.

## census of unmerged branches with a trial merge of each against main (merged from batch-branch-merge)

### The problem
On 2026-10-15 between 17:43 and 18:02 a batch of branches was merged by hand into root, tv-screener, tv-core and
tv-blend. The census was ad-hoc loops (`git rev-list --count`, `merge-base --is-ancestor` against context-v4, a
branch-only diff function), and the per-branch calls were made in prose: "spruce is older than what's on main ...
keeping main's side", "Both cloud sessions wrote a RESTART v4 ... newest wins". merge-cloud-branch covers one
branch at a time and says nothing about batches, unions or newest-wins. Deciding the policy before the first merge
is what keeps a batch from becoming a string of improvised conflict calls.

### Procedure
1. Per repo (root and each submodule): `git fetch --prune`, then the census:
   `python branch_census.py --repo <repo> --base origin/main` (tv-* projects: `--base origin/master`).
2. Read every row's policy and settle the ASK rows first: DO-NOT-LAND / NEEDS_MAX go to Max in one batched brief
   (landing-inbox for pasted instructions; Max's newest instruction wins); chain conflicts go through
   chain-fork-guard.
3. For each branch you will merge, run branch-followup-scan; open follow-ups ride along in the merge commit or
   stay listed.
4. Merge in the printed order (#1, #2, ... = oldest first) in a scratch clone, one branch per merge commit:
   - MERGE: `git merge --no-ff <ref>`.
   - MERGE+UNION: let it conflict, then precommit-bundle (ledgers) / decision-renumber (DECISIONS.md).
   - NEWEST-WINS theirs/ours: take that side for the conflicted docs only (`git checkout --theirs/--ours -- <doc>`
     inside the scratch clone; if the guard blocks it, see guard-respect), union any ledgers, and say which version lost in the commit message.
   - REVIEW: read the code conflict; if it is another session's file or large, hand it back (merge-cloud-branch 4).
   - SKIP: nothing to do; CONTAINED rows land with their container.
5. After each merge: precommit-bundle on the staged files; after the batch: the full check once
   (blame-failure-by-branch if anything is red), then land-a-change into the live repo.
6. Paste the printed `DECISION ...` lines (edited to what you actually did) into the landing record / session ledger.
   Branch deletion afterwards follows the D157 rule (archive tag + sha check, then delete).

### Usage
```
python branch_census.py --repo C:\Autotrade\tv-blend --base origin/master
 #1 NEWEST-WINS ours   refs/remotes/origin/claude/spruce  @1a2b3c4  +3/-41  2026-10-11  STALE
      main is newer on a conflicted doc (stale branch): keep main's side
      conflicts: RESTART.md [doc]
 #2 MERGE+UNION        refs/remotes/origin/claude/blend-v3  @5d6e7f8  +6/-2  2026-10-15
      append-only conflicts only: precommit-bundle
    ASK                refs/remotes/origin/claude/d70-retire  @9a8b7c6  +2/-0  2026-10-15
      commit messages say DO-NOT-LAND
    SKIP               refs/remotes/origin/claude/old-pass  @0f1e2d3  +0/-12  2026-10-09
      already an ancestor of the base
DECISION refs/remotes/origin/claude/spruce @ 1a2b3c4: NEWEST-WINS ours - main is newer ...
python branch_census.py --selftest
```
`--refs refs/heads/` for local branches, `--stale-days N` (default 7), `--json`. Read-only: it never merges,
fetches or writes.

### Proof
`--selftest`: 13 checks on a throwaway repo with ten branches covering every policy (merged, contained, clean,
progress.txt union, chain conflict, DO NOT LAND, add/add doc newer and older, code conflict), the oldest-first
order, one DECISION line per branch, and the repo left untouched. Planted 5, caught 5 (contained check removed,
chain check removed, newest-wins always theirs, order by name, DO NOT LAND merged).

Built as a NEW skill rather than a section of merge-cloud-branch (its own trigger and tool); merge-cloud-branch
gets a See-also patch. Pairs with merge-cloud-branch, speciation (drift of one pair), branch-followup-scan,
precommit-bundle, decision-renumber, chain-fork-guard, landing-inbox, precommit-bundle,
blame-failure-by-branch, land-a-change, guard-respect.
