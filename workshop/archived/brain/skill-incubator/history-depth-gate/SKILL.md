---
name: history-depth-gate
description: Refuse every "it is NOT in git history" claim that the clone cannot prove - give each repo one status (FULL, or SHALLOW commits=N with its oldest boundary, HISTORY_UNREADABLE, GRAFTED, REPLACED n, SINGLE_BRANCH, REFS_MISSING n and TAGS_MISSING n for origin heads and tags no local ref reaches, REFS_UNCHECKED under --no-remote, BEHIND n when HEAD lacks the default branch ls-remote names, EMPTY submodule folder, MISSING, and more), grep `git log --all` for card ids - literal or inside a range like GT117-GT123 - as FOUND sha@branch (a subject that records the landing), MENTIONED (only named), ABSENT_PROVEN (only under --root, every pooled repo FULL) or ABSENT_UNPROVEN, look up a commit id as an id ("commit 71fa51e is missing"), wrap a card counter so that while any repo is not FULL every OPEN/NOT_BUILT becomes UNASSESSED and the verdict UNREPRESENTATIVE, print the fetch commands that make a clone FULL, and lint Python tools that read history with no shallow guard. Use whenever an audit, count, handoff or plan tool says a card is OPEN or NOT_BUILT, "never landed" or "no commit names GTnnn", or whenever you read log, rev-list, branch --contains or merge-base in a clone you did not fully fetch yourself - above all at the start of a cloud session that continues from a handoff (on 2026-11-07 a shallow tv-blend clone hid GT45 + GT48, landed 19 days earlier, and a handoff told the next session to build them). Pairs with plan-vs-git, card-build-receipt, tree-status, autotrade-start and tools/history_check.py.
---

# history-depth-gate

**A missing commit is only evidence in a clone that holds all of history.** A shallow clone stops at a boundary, a
single-branch clone never sees side branches, a stale remote ref hides the newest commits (also when the new commit's
object is already here, through FETCH_HEAD or an alternates store), a tag-only commit never arrives with a plain
fetch, a grafts file, a replace ref or a deleted `.git/shallow` cuts history without any shallow flag, an
uninitialised submodule folder holds nothing at all, and a repo nobody checked holds whatever it holds. In each, `git
log --all | grep GT45` prints nothing whether or not GT45 landed, and the silence reads as "not built". That is a
wrong value, not a missing one (limit 0).

**The incident (cloud session 012R3CnZ, 2026-11-07).** The 0322 handoff
(`brain/handoffs/2026-11-07_0322_469916df_after-107.md`, line 74) said "Build work: phase 3's first open card, GT45,
then GT48." Session 012r3cnc's 0838 handoff (`brain/handoffs/2026-11-07_0838_012r3cnc_after-114.md`) says the 0322
session's checkout "had no project-repo history to see it (shallow, empty submodule folders)"; session 012R3CnZ read
that handoff at 08:41:21Z (from origin/claude/intelligent-hopper-07rccg) and wrote its own later
(`2026-11-07_1647_012r3cnz_review-phase3-skills.md`). At 08:42:41Z, 012R3CnZ itself, in a fresh tv-blend clone: `git
rev-parse --is-shallow-repository` printed `true`, `git branch -a` showed one remote branch, and the grep for
`71fa51e|GT45|GT48` printed nothing. After `git fetch --unshallow` and the wildcard refspec (08:42:54Z): 64 commits on
HEAD (`rev-list --count HEAD`; 66 across all branches, the 2 extra being side-branch commits that were already there)
and 6 remote branches (`git branch -r | wc -l` printed 7: it counts the `origin/HEAD -> origin/master` line), and
`71fa51e GT45 + GT47 + GT48: the door charges the declared search size ...`, committed 2026-10-19. The root's GT123 is
`1e6f407d` ("Phase 3 Block C landed: GT117-GT123, GT151, ..."), which names GT118 to GT122 only inside the range, so a
literal-id grep would miss them. `plans/card_audit.py` reads `git log HEAD` in every repo and contains no "shallow"
check at all. The 12 phase-3 cards the session then re-checked (`phase3_results.json`) were truly NOT_BUILT, but only
because full clones had been fetched first. HEAD never moved that day (the tv-blend reflog holds only the clone,
332d89d): the counts changed after `--unshallow` and the wildcard fetch alone. A HEAD behind origin was not part of
this incident; it is a separate hazard (BEHIND, below), because card_audit.py reads `git log HEAD`.
`tools/history_check.py` already refuses a shallow clone for limit 7. This skill applies the same rule to every count.

## How

1. Before you believe any OPEN, NOT_BUILT or "not in history" claim, run the report. Every repo must be FULL.
2. Not FULL: run `--plan`, read the commands, run them yourself (they only fetch), and run the report again.
3. Count through `--wrap`. While any repo is not FULL, every OPEN/NOT_BUILT card (GT and H ids) prints as
   `UNASSESSED <repo>:<reason>,...`, every other count line is tagged `[UNREPRESENTATIVE: ...]`, and the verdict is
   UNREPRESENTATIVE (exit 2) even when the tool printed only a headline. Report that status, not the count.
4. Searching for a card id: use `--grep`. FOUND means a commit subject records the card as landed by card_audit.py's
   rules (`GT45 + GT48: ...`, `GT196 landed`, `Block C landed: GT117-GT123`); `(in range GT117-GT123)` says the id
   was named only inside such a range. MENTIONED means commits only name the id - a handoff body ("GT45/GT48 were
   already landed"), the commit that wrote the card into the plan ("the ERN build cards GT230-GT250"), a "not built"
   note - and is never evidence of a landing; the line goes on with the landing's absence status. ABSENT is proof
   only as ABSENT_PROVEN, which needs `--root` at a root with a `.gitmodules` (card_audit.py pools the root and
   every submodule, so a landing may sit in any of them), and never under `--no-remote`.
5. Claiming a commit is missing ("71fa51e never reached master"): `--grep 71fa51e`. An id of 7 to 40 hex digits is
   looked up as a commit, never matched against message text: FOUND `sha@branch (the commit itself, repo)`,
   UNREACHABLE (the object is here, no ref holds it), AMBIGUOUS, or `no such commit:` and the absence status.

## The tool (ships with this skill): `history_depth_gate.py`, stdlib + git CLI, read-only

Selftest 43/43 inside an Autotrade checkout (42 plus one SKIP elsewhere), about 10 s.

```
python history_depth_gate.py --root /home/user/Autotrade        # root, .gitmodules, every repo a card names
python history_depth_gate.py --root /home/user/Autotrade --grep GT45 GT123
python history_depth_gate.py --root . --wrap python3 plans/card_audit.py --waves     # or --path, --git DIR
python history_depth_gate.py --root . --plan                    # prints fetch commands; runs nothing
python history_depth_gate.py --lint plans                       # UNGUARDED file:line for history reads
python history_depth_gate.py --selftest
```

- Repos are found as card_audit.py finds them: `root/<name>` with a `.git`, else a sibling clone `*-<name>` (the
  cloud layout `/home/user/autotrade-tv-blend`), else the empty folder, which reports EMPTY. A card's repos come from
  its `- repo:` line (`harness` and `tests` mean tv-tests; forge, lens, desk and exec are root folders) plus root. A
  card with no `- repo:` line depends on every repo. That mapping only orders `--grep`'s search; under `--wrap` every
  card depends on every repo, because card_audit.py pools the commit subjects of all the repos it reads, so GT45
  (`- repo: blend`) counts as landed by a `GT45: ...` commit in tv-core too.
- The remote check is one `git ls-remote --symref origin`: origin's heads, its tags and the branch its HEAD names.
- A narrow fetch refspec is not counted against a clone while every head of `ls-remote` is reachable from a local ref.
  It stays a note. With `--no-remote`, it counts as SINGLE_BRANCH.
- `--no-remote` skips `ls-remote`, so no head is compared: every clone gets REFS_UNCHECKED, nothing is FULL, and no
  absence is ABSENT_PROVEN (origin may have moved on since the last fetch). FOUND still holds. Use it offline for a
  quick look, never for an absence claim.
- REFS_MISSING n counts origin heads whose tip no local ref reaches: the object is missing, or it is here but only
  through FETCH_HEAD (`git fetch origin <branch>` under a narrow refspec writes no tracking ref) or an alternates
  store (`clone --shared`, `--reference`). A tracking ref of the same name proves nothing until it holds the tip.
  On 2026-11-07 the root showed `REFS_MISSING 1` at 16:47Z and tv-core at 19:15Z (origin's master had moved on).
- TAGS_MISSING n is the same for origin's tags (annotated tags by the commit they point at). A commit kept only
  under a tag is not followed by a plain `git fetch`; `--plan` prints `git fetch --tags origin`. On 2026-11-07 the
  real clones lacked archive tags: root 4, tv-core 11, tv-tests 10, tv-screener 6 (tv-blend's origin has none). It
  counts against `--wrap` too, although card_audit.py reads only HEAD: the gate does not know what a wrapped tool
  reads.
- HISTORY_UNREADABLE: `git rev-list --all --quiet` failed. Commits are missing although git sees no shallow
  boundary (a deleted `.git/shallow`, a lost pack), or git failed or timed out. `--plan` prints
  `git fetch --refetch origin` (it made such a clone FULL in the selftest) and the `fsck --connectivity-only` that
  names what is missing.
- NO_REMOTE_HEADS: origin lists no branch (an empty or new mirror after `set-url`); it vouches for nothing.
  NO_ORIGIN, REMOTE_UNREACHABLE and GIT_ERROR <probe> (a git probe failed) also count against the clone.
- GRAFTED (a non-empty `info/grafts`) and REPLACED n (refs under `refs/replace`, and under the base
  `GIT_REPLACE_REF_BASE` names when it is set) hide commits from `git log --all`
  while `--is-shallow-repository` still says false; both count against the clone. `--plan` prints only comments for
  them: removing a grafts file or a replace ref is a local edit, and your call.
- BEHIND n counts commits on origin's default branch that HEAD lacks, even when every ref is fetched. The branch is
  the one `ls-remote` says origin's HEAD names (or origin's only head), never the local `origin/HEAD`, which goes
  stale: after origin renames master to main and a `fetch --prune`, it names a deleted ref, and `remote set-head`
  can point it anywhere. When no branch can be named the status is DEFAULT_UNKNOWN, and when the count fails,
  BEHIND_UNCHECKED; neither is silence. Under `--no-remote` the local `origin/HEAD` is used when it still resolves,
  else origin/main, else origin/master. `--wrap` then marks the repo's cards UNASSESSED and `--plan` prints
  `git merge --ff-only origin/<branch>`. `--grep` ignores BEHIND: `--all` already sees origin/*.
- Exit codes: 0 when everything is FULL or REPRESENTATIVE, 2 when it is not (the report, `--plan`, `--grep` and
  `--wrap` alike), 3 when the `--wrap` command exits non-zero or cannot start, 1 for lint findings or a failed
  selftest. Exit 3 prints `VERDICT WRAPPED_FAILED (wrapped exit N; ...; clones: <verdict>)` and never REPRESENTATIVE,
  so `gate --wrap counter && next` stops on a crashed counter. card_audit.py itself exits 1 for its own findings
  (INCONSISTENCIES, a CYCLE, MISSING under `--verify`), so read its output: the gate vouches for no count then.
- `--wrap` also checks the repos the wrapped tool reads that `--root`/`--repo` did not name: every `--git DIR` (or
  `--git=DIR`) in its argv, resolved against its cwd (the root); for a card_audit.py run as a path
  (`plans/card_audit.py`, a scratch copy as the incident's `mergetest`) or as a module (`-m plans.card_audit`), every
  checkout its own `default_repos` finds from the root it sits in, whether or not that is `--root`; and, under
  `--root`, the checkout each `--repo NAME=PATH` shadows (root, a submodule, or a checkout that exists), because a
  tool reading the root's layout reads that one, not PATH. A card_audit named in any other way (inside a `-c` string
  or a shell line, a path that is no file) prints UNRESOLVED. They print as `git:DIR`, `script-root:...`,
  `script-root/<name>`, `shadowed:<name>` and `unresolved:...`, and every card depends on them, so a FULL `--repo`
  beside a shallow twin card_audit.py reads is UNREPRESENTATIVE, never REPRESENTATIVE.
- `--grep` takes GT ids, card_audit's H-A..H-G ids (same landing rules, no ranges), commit ids (7 to 40 hex digits,
  any case, looked up as commits as in How step 5) and free regexes. Any other id (`O5`, `D187`) is searched as a word
  and prints MATCHED at most, never FOUND, because card_audit.py records landings for GT and H ids alone. A regex that
  does not compile prints `BAD_PATTERN (...)` and the verdict is UNREPRESENTATIVE (exit 2). An id must be written as
  the plan writes it (`GT45`, `GT07`, `H-C`): `gt45`, `GT045`, `GT7` or `h-c` prints `NONCANONICAL_ID (write it as the
  plan does: GT45; not searched)` and exit 2, because `git log` matching is case- and digit-exact and would otherwise
  report ABSENT_PROVEN for a card that landed.
- `--grep` reads each commit's subject as git's `%s` (card_audit.py's `git_subjects`), which joins the whole first
  paragraph onto one line: `Block C landed:` with `GT117-GT123` on the next line (no blank line) is one landing
  subject. Ids match on word boundaries and ranges only as `GT117-GT123`, exactly as card_audit's `_ID` and `card_ids`
  (so `GT45a`, `x_GT46`, `GT130–GT132` with an en dash and `GT140-145` are no landing, there or here). On 2026-11-07
  every one of card_audit's commit landings in the five present repos was FOUND: 84 at 19:20Z, and all 85 again
  after this round's changes (`commit_landings` over `default_repos`, about 20:00Z).
- `--grep` proves an absence only over the whole set card_audit.py pools: `--root` at a root that has a
  `.gitmodules`, which brings in the root, every submodule and every repo a card names. Without `--root` every
  absence is `ABSENT_UNPROVEN ... root+submodules:NOT_CHECKED (no --root)`, and the card's own repos that were not
  given print as `tv-core:NOT_CHECKED`; a `--root` with no `.gitmodules` (a submodule clone) prints
  `submodules:NOT_CHECKED (--root has no .gitmodules)`. Exit 2 either way. FOUND needs no such scope: a landing
  commit seen is a landing commit.
- `--grep` picks the card's own repos (its `- repo:` line, from `--cards` or ROOT/plans/PLANactive.md) before the
  other repos and root and, within a repo, the oldest landing
  commit, so a later root pointer or handoff cannot stand in for the build. The sha it shows can differ from the one
  card_audit.py cites, which takes the oldest landing across all repos and HEAD only (2026-11-07: GT201's tv-tests
  0535140 against card_audit's tv-blend 2a40224, both landings of that two-repo card; GT124's tv-tests side-branch
  810fd0e against a root commit). A pattern that is not a card id (a free regex) prints MATCHED, never FOUND.
- `--wrap` ends with `COUNTS the tool's own: <its headline, e.g. open cards 475> (UNREPRESENTATIVE) | distinct ids on
  its OPEN/NOT_BUILT/listing lines: N -> OPEN/NOT_BUILT a, UNASSESSED b`. The two figures differ on purpose: the first
  is what the wrapped tool claimed (475 on the real root at 19:15Z), the second is how many ids the gate saw on lines
  it could tag (OPEN or NOT_BUILT lines, `wave` and `phase N: k open` lines, CRITICAL_PATH and `unlocks the most:`).
- The selftest replays the incident in a temp dir. The origin has a base commit, tv-blend 71fa51e's exact subject
  ("GT45 + GT47 + GT48: ... books are linted when built; ...") four commits deep and followed by a later "GT48 fix:
  ..." (so GT48 must be FOUND at the landing, the oldest, not at the fix), and a side branch with root 1e6f407d's
  exact subject ("Phase 3 Block C landed: GT117-GT123, GT151, ..."). A `--depth 1 --single-branch` clone and an empty
  submodule folder must give SHALLOW commits=1 + SINGLE_BRANCH + REFS_MISSING 1 and EMPTY. GT45, GT123 and GT120 must be
  ABSENT_UNPROVEN (GT45 although the shallow tip is a handoff commit whose body says "GT45/GT48 were already landed"),
  `--plan` must exit 2, and a wrapped mini card counter must turn OPEN into UNASSESSED (CRITICAL_PATH ids too) and
  print its own headline apart from the ids seen. After the `--plan` commands: GT45 and GT48 FOUND on master at the
  landing sha, GT123 FOUND on the side branch, GT120 FOUND `in range GT117-GT123`, GT46 (named only in the handoff
  body) and GT240 (inside a plan commit's GT230-GT250) MENTIONED, GT240 with ABSENT_PROVEN and GT46 with
  `ABSENT_UNPROVEN tv-core:NOT_CHECKED` (its card names tv-core, which that call did not check), a root repo's own
  "GT45 landed: pointer bump" losing to tv-blend's landing, GT124 and GT999 ABSENT_PROVEN, `--plan` exits 0, `H-C:
  ...` FOUND and `H-D` (named in a plan subject) MENTIONED, `--grep 'GT4['` BAD_PATTERN and UNREPRESENTATIVE, and `O5`
  (named in the Block C subject) MATCHED, not FOUND. Through
  the CLI, with tv-blend FULL and an Autotrade-like root whose own commit lands GT124: `--repo tv-blend` alone must
  give GT124, GT125 and a free regex `ABSENT_UNPROVEN root+submodules:NOT_CHECKED` and exit 2, with `--cards` also
  `tv-core:NOT_CHECKED, tv-tests:NOT_CHECKED`, `--root` must give GT124 FOUND in root (exit 0), `--root` with every
  pooled repo FULL must give GT125 ABSENT_PROVEN (exit 0), and `--root` at a repo with no `.gitmodules` must exit 2.
  In that FULL root, `--grep` of the root's HEAD (7 digits), of tv-blend's GT45 commit (40 digits, and 8 in
  capitals) must be FOUND as the commit itself, and `abcdef1` `no such commit: ABSENT_PROVEN` (exit 0). A
  FULL clone with a grafts file on its tip, then with a replace ref, must be GRAFTED / REPLACED 1 and GT45
  ABSENT_UNPROVEN. With tv-blend FULL, `--wrap` of a counter that reads a shallow `--git DIR`, or of a scratch-copy
  `card_audit.py` outside any root, must exit 2 with `UNASSESSED git:` / `UNASSESSED script-root:` (with `--cards`, so
  the extra repo is no card's own). With tv-blend FULL and a shallow tv-core, a counter printing only `open cards 7;
  weights S=1`, one printing `H-C: OPEN`, and one printing `GT45: OPEN` (GT45's card names blend alone) must each exit
  2 with VERDICT UNREPRESENTATIVE, the last two tagged `UNASSESSED tv-core:`. A commit `Phase 3 Block C landed:` +
  newline + `GT117-GT123 ...` must give GT120 and GT123 FOUND; `GT45a: ...`, `x_GT46 landed`, an en-dash range and
  `GT140-145` must give no FOUND, and so must card_audit's `_PARTIAL` and `_NEGATED` cases `GT44 (tv-core part
  LANDED)`, `not landed: GT150 ...` and `GT152 not yet landed`; `gt45`, `GT045`, `GT7` and `h-c` must be
  NONCANONICAL_ID (UNREPRESENTATIVE) while `GT07` is searched. Then origin gains a GT200 commit: `--no-remote` must
  give REFS_UNCHECKED and ABSENT_UNPROVEN, the remote check REFS_MISSING 1. A full clone that fetched "GT300: the card
  is built" without merging must be BEHIND 1 (UNASSESSED under `--wrap`, `merge --ff-only` in `--plan`, FOUND under
  `--grep`). On FULL clones a wrapped tool that raises, exits 3 after printing `GT45: OPEN`, or does not exist must
  give WRAPPED_FAILED and exit 3; the CLI's `--grep` with `--cards` must take tv-blend's landing over another repo's
  "GT45 landed" listed first. The lint must flag an unguarded call, an argv list held in a variable, an f-string
  `os.popen`, the git executable held in a name (`GIT = 'git'` used in an argv list or an f-string), a file whose only
  "guard" is a comment and a docstring, and a non-test tool that clones then reads; call a test file that clones its
  own repo, or whose conftest.py (in its folder or a parent) git-inits, SELF_BUILT, and flag a test with neither;
  ignore prose inside data and print/logging calls; and flag prose assigned straight to a name (`HINT = 'run git log
  --all ...'`), the documented over-flag below. Under an Autotrade checkout it must also flag `plans/card_audit.py`,
  pass `tools/history_check.py` and `tools/versions.py`, and call `tools/hooks/test_history_guard.py`,
  `factory/tests/test_merge.py` and `fleet/tests/test_claims.py` SELF_BUILT; elsewhere that step prints SKIP and is
  not counted.
- Round 3 of the selftest replays the attacks that found false cleans. A `clone --shared` whose origin then gains
  "GT55: landed on master", and a clone with tv-blend's narrow refspec after `git fetch origin agent/wave1` brought
  "GT52: ..." into FETCH_HEAD only, must be REFS_MISSING 1 (the second also SINGLE_BRANCH) and ABSENT_UNPROVEN. A
  `--no-single-branch --depth 3` clone with `.git/shallow` deleted must be HISTORY_UNREADABLE, a `--grep` told it is
  FULL must still print `LOG_FAILED(exit 128)` and no proof, and `--plan`'s `fetch --refetch` must make it FULL. An
  origin that renames master to main (then `fetch --prune`), and a clone after `remote set-head origin stale`, must be
  `BEHIND 1 origin/main` (UNASSESSED under `--wrap`). An origin with no heads must be NO_REMOTE_HEADS; a replace ref
  under `GIT_REPLACE_REF_BASE` REPLACED 1. A `--depth 2` clone of a merge whose two boundaries are 2026-10-05 and
  2026-10-20 must print `SHALLOW commits=3 oldest=<sha>@2026-10-05`. With a FULL `--repo tv-blend`, a root whose
  sibling `Root-tv-blend` is depth 1 must give exit 2 for `--wrap python3 plans/card_audit.py` (`script-root/tv-blend`),
  for a generic counter (`shadowed:tv-blend`) and for `-m plans.card_audit` without `--root`; in an all-FULL twin
  layout, `sh -c "python3 plans/card_audit.py"` must be UNRESOLVED (exit 2) while the path and `-m` forms stay
  REPRESENTATIVE (exit 0). A commit kept only under tag rel-gt56 must be TAGS_MISSING 1 and ABSENT_UNPROVEN, then FULL
  and FOUND `@tag:rel-gt56` after `--plan`'s `fetch --tags`.
- Every check that guards a fix was shown to fail on the code before its fix (round 3: the new selftest spliced onto
  the old code gave 31/42, the 11 new or changed checks failing) and when its fix alone is reverted (15 mutation runs,
  each killed); the hint.py case pins a documented limit.

## What it does NOT do

- `--wrap` vouches for nothing while any repo it checked is not FULL: the verdict is then UNREPRESENTATIVE (exit 2)
  for every wrapped command, also one that reads no history (card_audit.py's `--no-git`, its plain plan audit). On
  the real root on 2026-11-07 that is always the case (seven EMPTY submodules of the eleven in `.gitmodules`, and
  TAGS_MISSING in root, tv-core, tv-tests and tv-screener). This is deliberate:
  the gate cannot tell which of a tool's counts depend on the clones.
- `--wrap` judges what HEAD and origin's default branch hold (BEHIND). A card landed only on an unmerged side branch
  (neither HEAD nor origin's default branch has it) stays OPEN under REPRESENTATIVE, because card_audit.py reads
  `git log HEAD` and so would any merge into HEAD. `--grep` still reports such a landing FOUND with its branch name
  (as GT123 on `agent/wave1` in the selftest); run `--grep` on any OPEN card you are about to build.
- `--wrap` sees only the repos it can name: `--root`/`--repo`, the checkouts a `--repo` shadows, the wrapped argv's
  `--git DIR`, and the checkouts of a card_audit.py run as a path or `-m` module (any other mention of card_audit in
  the argv is UNRESOLVED). A counter that finds repos another way (an env var, a config file, a hard-coded path, a
  wrapper script that runs card_audit itself, a `cd` inside a shell line that does not name card_audit) reads repos
  the gate never checked, and its verdict then vouches for the wrong clones. A `-m` module is looked for under the cwd
  only (`plans/card_audit.py` for `plans.card_audit`); one found through PYTHONPATH is UNRESOLVED. card_audit.py's
  `--no-git` reads the plan text only; the gate still tags its OPEN lines by the clones.
- `--grep`'s ABSENT_UNPROVEN lists every repo that is not FULL or not checked, also repos the card's `- repo:` line
  does not name (on the real root on 2026-11-07, GT230 lists the seven EMPTY submodules and the four clones with
  TAGS_MISSING). That is noisy on purpose: a landing
  subject may sit in any repo card_audit.py reads, so no absence is proven while one of them is unchecked.
- It takes `origin`'s branches and tags as the whole of history. A clone of a clone, or of a stale mirror, is judged
  against that copy: it can be FULL while GitHub holds more. Check `git remote get-url origin` when the clone was not
  made from GitHub. Other refs on origin (GitHub's `refs/pull/*`, notes) are not compared: a commit only on a closed
  pull request's ref is reported absent when every repo is FULL.
- It does not know which repos make up the project beyond `--root`'s `.gitmodules` and the plan's `- repo:` lines;
  a project repo that is neither (a plain folder with its own `.git`) is not pooled, as in card_audit.py.
- `--plan` prints `fetch --unshallow` first. Where a git policy hook refuses it (some cloud environments), the
  commented `fetch --depth=1000` is the fallback; it makes the clone FULL only when history is under 1000 commits
  deep, and the gate, re-run, says which.

- It never fetches, clones or edits a repo by itself. `--plan` only prints commands; the person or agent runs them
  (limit 7: nothing here can rewrite history). The selftest writes only inside its temp dir. Its git probes run with
  `GIT_NO_LAZY_FETCH=1`, so in a partial clone a missing object reads as missing instead of being fetched; git older
  than 2.44 (2.43 here) ignores that variable and may fetch the object (never a ref).
- It does not decide that a card landed. FOUND means a commit subject has a landing form that names the id; a
  subject like "GT45: not built yet" still reads as one, as it does in card_audit.py. Whether that commit is the
  card's build is for `card-build-receipt` and `plan-vs-git`.
- It does not change `plans/card_audit.py`. Adding a shallow guard there (and to the other tools the lint flags,
  2026-11-07: plans/plans_in_use.py, retention_scan.py, silent_branches.py, the three
  plans/what_survives_2026-10-30/receipts/harvest/scratch_{plan,ratio,repos}.py, and tools/wave_report.py, status.py,
  offsite.py, outside_guard.py, evo_run3_checks.py) is separate work. (handoff.py was once listed; its only "git log"
  is a printed message, and it reads no history.)
- A test file (`test_*.py`, `*_test.py`) that runs `git init` or `git clone` is SELF_BUILT, not UNGUARDED: it reads
  repos it built, as tools/hooks/test_history_guard.py builds a `--depth 1` clone on purpose and tools/test_versions.py
  builds a world in tmp_path. So is a test whose own file builds nothing when a `conftest.py` in its folder or a
  parent folder (up to the folder with the `.git`) git-inits or clones, as factory/tests/conftest.py and
  fleet/tests/conftest.py do for test_merge.py and test_claims.py. A test that also reads the real repo's history, or
  that does not use the conftest's fixture, would be missed.
- The lint works at file level. One guard in a file counts for every history read in it. A guard is an
  `is-shallow-repository` or `.git/shallow` string in code, a `--unshallow` git argument, or a call to an `is_shallow`
  helper; comments and docstrings never count, but a guard string inside a printed message still would. A string
  counts as a read only when it is passed to run/Popen/popen/system/check_output or assigned to a name, so a shell
  command built some other way (joined from parts, read from a file) is missed, and prose assigned to a name is
  flagged UNGUARDED (exit 1) although it reads nothing: `HINT = "run git log --all | grep GTnnn in a full clone"`, or
  `msg = f"... check git log --all ..."` then `print(msg)`. On 2026-11-07 none of the 12 UNGUARDED findings in plans/
  and tools/ (listed above) came from this case: each flagged line is a real git history read. Read the flagged line
  before acting on one. The git executable is recognised as the literal `git` (or a path ending in `git`/`git.exe`) or
  a plain name assigned such a literal; one found at run time (`shutil.which("git")`, an env var, a function argument)
  is missed, and so is a git helper called with the history verb after a non-literal argument (`git(".", *ARGS)`).
