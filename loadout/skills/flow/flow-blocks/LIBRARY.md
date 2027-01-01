# Every block and flow of the library

The formats and the commands: the `flow-blocks` skill (`flow-blocks.base/SKILL.md`). The 21 proven workflows: `WORKS.md`.

## Blocks and flows for any work

| Block | Kind | Does |
|---|---|---|
| `inspire` | think | pause and widen: three angles, one odd analogy, the riskiest guess, ONE move |
| `work` | do | the one move, smallest change, with a test |
| `first-hand` | play | use what you built in several real ways; LANDED.md (the `first-hand` skill) |
| `save-gate` | decide | pass (save or merge), fail (loop again), drop (the `save-gate` skill) |
| `inventory` | check | what is unused, untested, never played, with evidence |
| `pick-next` | decide | the next open item of a list (more), or none |
| `prove` | play | a real-run proof per item: a want only it can make appear |
| `hostile` | check | rerun on a hostile machine (ASCII, CRLF, space in TMPDIR) |
| `holes` | do | attack an area; prove each hole on a throwaway, fix small, lines +/- |
| `long-term` | check | judge by long sessions; TOO FEW is unknown; a silent guard is not dead |
| `ask-once` | carry | every approval in one question set, then run unattended |
| `receipts` | carry | results where future sessions find them (PROOF.md linked from CLAUDE.md) |
| `no-bloat` | do | diff size against value; remove what was not needed |
| `retire` | decide | keep or retire by three witnesses: wired, proven, pays |
| `handoff` | carry | Done / Left / Watch |
| `ask-ledger` | check | every owner ask, oldest first: DONE, NOT DONE, BLOCKED, evidence |
| `cleanup` | do | stop own background jobs, remove own leftovers, gate green |
| `retro` | think | longest, redone, corrected, stalled: one line each with the moment |
| `harvest` | do | a move made 2+ times with no block becomes a block or flow |
| `seeds` | think | the 3 best next steps, first command and cost each; none started |
| `split` | do | cut the ask into 3-7 one-subject blocks in .flow/plan.md (out, check, effort); no other work |
| `dream` | think | before a block's burst: what would make that one block great, one sentence (`--angle`) |
| `burst` | do | one helper, started clean with only the block's brief, works the block and hands back |
| `blind-judge` | decide | a read-only helper that did not make it reads the block against its check: pass, fail |
| `more-blocks` | decide | another block (more), all done (none), or a block failed its judge 3 times (stuck) |
| `evolve` | carry | keep the run's shape; at 3+ runs propose how the split should change |
| `pickup` | carry | start where the last session stopped: handoff, stub, memory, UNDONE, claims; ONE goal (PICKUP.md) |
| `fence` | check | `goal: ... \| done: <command>`, and the command run now, red (FENCE.md) |
| `search-first` | decide | graphify, fractal, already-done, do-not-reopen: new, extend, or exists (`stop=exists`) |
| `bee-brief` | check | Haiku bots hand over one card: files, the lines that matter, functions that do it already, notes (kits/hive) |
| `bee-seek` | check | a Haiku bot reads the repo's index and names the files the goal is about |
| `bee-twin` | check | a Haiku bot names functions that do the job already |
| `repro` | decide | the failure made to happen by one command, twice: seen, or unseen (`stop=unseen`) |
| `lock-in` | do | the fixed failure becomes a selftest case, incidents.txt line or memory failure, shown red on the old code |
| `verify-gate` | decide | the done-test and the repo's gate (verifyGHM `VERIFY OK`) in their own words: pass, fail |
| `gather` | check | the list a loop walks, `- [ ]` per item from `from=` (inventory.md, at most 12) |
| `triage` | decide | one open item checked against today's code: do, ask (one question), stale (with evidence) |
| `claim` | carry | claimGHM `act=claim` before the work, `act=release` after, so no two sessions build one thing |
| `pr-sort` | decide | one open PR by queue_status and its owner's word: land, fix, hold, close |
| `pr-green` | do | a `fix` PR to READY by the steward skill: merge base in, real red fixed, one push |
| `recheck` | check | one recorded claim's own command rerun today: HOLDS, BROKE, UNKNOWN |
| `census` | check | every open PR sorted DONE, ONE MORE PASS, LIVE or STALE, one next step each (census.md) |
| `refresh` | do | each STALE and ONE MORE PASS branch brought up to date in its own worktree; superseded duplicates closed |
| `mine` | think | the repo's own signals mined into N bounded tasks, each with evidence and a proving command, grouped by file |
| `integrate` | do | the wave's branches folded into the PR branch in an integration worktree; collisions checked, full check, push |
| `merge-self` | carry | merge it yourself when Max asked: immediate once the local gate passes on its head, else on READY |
| `pre-register` | carry | question, arms, benches, metrics, noise rule and predictions in PREREGISTERED.md before any run |
| `hold-out-exam` | do | a task no preset was tuned on, with a hidden grader; base fails, a reference passes |
| `start-price` | check | each arm's start context: first-request tokens, tool and skill counts |
| `breed` | do | the next contender from measured parts: the soup's champion, a cross of the two best, or the last winner with its losing gene fixed |
| `crown-verdict` | decide | a contender on every panel at once, by crownGHM's bar set beforehand; exits crowned, missing, not |
| `arm-tournament` | check | every arm on the held-out exam for N shuffled rounds, one row per run |
| `ceiling-check` | decide | every arm passes every check? the exam cannot rank: harden it (fail) or go on (pass) |
| `industry-bench` | check | arms on a seeded SWE-bench Verified subset, graded by the official harness |
| `paired-verdict` | decide | per task, arm minus control, paired; a winner only past the noise rule: keep, drop |
| `tool-rent` | check | one tool's start tokens per turn against what it saves on real tasks |
| `promote` | carry | a kept winner becomes the default for new sessions, with Max's yes and an undo |
| `free-play` | play | simulated people with their own goals and habits use the thing unscripted; transcripts, no score |
| `play-read` | check | every fault, friction, delight, surprise use and idea in the transcripts, each with its quote |
| `play-more` | decide | play again (more), the round found nothing new of ours (none), a fault survived two fixes (stuck) |

| Flow | Steps |
|---|---|
| `inspire-loop` | loop max=5 until save-gate pass or drop: inspire, work, first-hand, save-gate |
| `prove-everything` | inventory; loop until pick-next none: pick-next, prove, hostile, first-hand; receipts, save-gate |
| `holes` | ask-once, holes, no-bloat, receipts, save-gate |
| `overnight` | ask-once, use inspire-loop, receipts, handoff |
| `finale` | ask-ledger, first-hand, cleanup, retro, harvest, receipts, seeds, save-gate, handoff |
| `bursts` | split; loop until more-blocks none or stuck: dream, burst, blind-judge, more-blocks; save-gate, evolve, handoff |
| `pickup` | pickup, claim, fence: the first minutes of a session |
| `forge` | fence, search-first (stop exists); loop until save-gate: inspire, work, first-hand, verify-gate, save-gate; hostile, no-bloat, verify-gate (stop fail), receipts, claim release, handoff |
| `fix` | fence, search-first (stop exists), repro (stop unseen); loop until verify-gate pass: work, verify-gate; lock-in, no-bloat, receipts, save-gate |
| `undone-sweep` | gather UNDONE.md; loop until pick-next none: pick-next, triage, work, verify-gate; receipts, handoff |
| `land-prs` | ask-once, gather open PRs; loop until pick-next none: pick-next, pr-sort, pr-green; handoff |
| `stale-claims` | gather PROOF.md and memory claims; loop until pick-next none: pick-next, recheck; receipts, seeds, handoff |
| `whole-session` | use pickup; the bursts steps (its handoff left to the finale); claim release; use finale |
| `fleet-sweep` | census, refresh, census, save-gate: every open PR sorted, stale ones brought up to date; no merging |
| `discover` | free-play, play-read; loop until play-more none or stuck: inspire, work, first-hand, free-play, play-read, play-more; save-gate, harvest, handoff |
| `fleet-wave` | ask-once, mine, work, integrate, no-bloat, save-gate: N bounded fixes the repo asks for, as one checked PR |
| `preset-tournament`, `layer-evolution`, `memory-gauntlet`, `tool-rent`, `crown-default` | the bench flows: pre-register, price, race arms, paired verdict, promote |
| `rebuild-ghm` | a whole job as one flow: play, list, then one line at a time to a draft pull request; `flow.py zoom rebuild-ghm 0` to `3`. Needs the kit flow.guards |
| `wake-in-toy`, `grow-one`, `strange-idea`, `prove-both-ways`, `ship-draft` | its parts, each with its own guards; each runs alone too |

## Blocks of the 21 proven workflows

| Block | Kind | Who says it is done | Does |
|---|---|---|---|
| `list-asks` | check | the runner does it | Cut the owner's words into numbered asks, by code. |
| `attach-proofs` | think | a gate | Give every ask the command that would prove it done, before doing any of it. |
| `close-asks` | do | you | Do the asks that are not proved yet, oldest first. |
| `prove-asks` | decide | the runner does it | Run every proof now and on the code as it was before: done means it holds now and did not then. |
| `scan-diff` | check | the runner does it | Find in the branch's own lines what a reviewer would send back. |
| `clean-findings` | do | you | Fix each finding, read the diff once as a stranger, and simplify what is left. |
| `rescan-diff` | decide | the runner does it | The same scan again, and the suite: nothing open, nothing red. |
| `commit-words` | carry | a gate | Write the commit or pull request text from the diff, not from memory. |
| `clock-it` | check | the runner does it | Time the command, keep what it prints, and see where the time goes. |
| `one-speedup` | do | you | Make the one change the profile points at. |
| `race-it` | decide | the runner does it | Old code against new, turn by turn on one machine: faster past the noise, and the same answer. |
| `weigh-page` | check | the runner does it | Weigh the rules page every session reads, and seal every fact and order in it. |
| `slim-page` | do | you | Cut the page, moving what is only sometimes needed behind a link. |
| `still-said` | decide | the runner does it | The page is lighter and nothing it said is lost. |
| `red-case` | do | a gate | Write the smallest check that shows the bug, and see it fail before anything is touched. |
| `fix-cause` | do | you | Fix the cause the locked check shows, with the fewest lines that do it. |
| `green-gate` | decide | the runner does it | The locked check is green twice, the suite no worse, and every hunk of the fix is needed. |
| `gather-state` | check | the runner does it | List what the next session cannot see: uncommitted files, commits only here, stashes, open promises. |
| `write-handoff` | carry | you | Write the handoff so that each done line can be checked by someone who was not here. |
| `walk-handoff` | decide | the runner does it | A clean copy walks the handoff: every done line is run where only the commits are. |
| `plant-bugs` | decide | the runner does it | Plant small bugs in a copy, one at a time, and see which the tests never notice. |
| `kill-survivors` | do | you | Write tests that catch the bugs the suite slept through. |
| `retest-bugs` | decide | the runner does it | Plant the same bugs again: enough are caught now, and no new test is flaky or brittle. |
| `burn-river` | think | a gate | Write down the three answers anyone would give, and make them illegal. |
| `escape-cage` | think | a gate | Answer inside the cage: none of the three, and still true. |
| `cold-eye` | check | a gate | A stranger says whether the answer is one of the three old ideas in other words. |
| `cage-judge` | decide | the runner does it | Say whether the answer got out: the anchor holds, and a stranger knows it for none of the three. |
| `name-anchor` | think | a gate | Say the outcome in one sentence, and which files are it, before looking at the record. |
| `record-drift` | check | the runner does it | Mark every commit as the outcome, mixed, or work about the work, and draw it. |
| `read-seismo` | carry | a gate | Say what the record shows, without spin, and the one act that touches the goal next. |
| `keep-first` | check | the runner does it | Keep the page as it is, as version 0. |
| `revise-once` | do | you | One honest round on the page, and own up to every change. |
| `contraction` | decide | the runner does it | Measure how far this round moved the page: closing in, going round, or running away. |
| `plant-lies` | do | the runner does it | Put a few quiet bugs in a review copy, and seal which ones. |
| `hunt-cold` | check | you | A fresh reader hunts the review copy, not knowing which bugs are planted. |
| `reveal-lies` | decide | the runner does it | Open the key: how many of the planted bugs did the reader find? |
| `prove-suspects` | check | a gate | Show each suspect on the real file, or clear it. |
| `hide-future` | check | the runner does it | Hide the repo's last commits and write down only what was known before them. |
| `foretell` | think | a gate | Say for each file how likely the next commits are to change it. |
| `settle-forecast` | decide | the runner does it | Open the future: was the forecast better than plain habit? |
| `bury-module` | check | the runner does it | Take one module out of a copy of the repo, once its tests are shown to miss it. |
| `write-will` | carry | a gate | Describe the module so well that it could be written again from the description alone. |
| `rebuild-blind` | do | you | Someone who never saw the module writes it again from its description. |
| `rise-again` | decide | the runner does it | Put the rebuilt module in the grave and run the tests. |
| `arraign-guards` | check | the runner does it | Hand every guard hook the same bad acts and some innocent ones, in a throwaway clone. |
| `speak-for-silent` | think | a gate | For each guard that refused nothing, bring the act it exists for, or propose its retirement. |
| `export-flow` | do | the runner does it | Write a flow as a fab0 pipeline. |
| `ask-fab0` | check | a gate | Let fab0 itself say whether the pipeline is valid. |
| `load-fixes` | decide | the runner does it | Look in the sibling repos for the lines this repo's fixes took out. |
| `prove-cargo` | check | a gate | Show each fault in the sibling, or clear it. |
| `read-orders` | check | the runner does it | Read a protocol file into its numbered orders. |
| `bind-orders` | think | a gate | Find for each order the code that holds it here, or say it is only words. |
| `mine-laws` | check | the runner does it | Let Assay read the repo's history for what has always been true of each file. |
| `choose-laws` | think | a gate | Pick the few laws whose break would really hurt. |
| `laws-bite` | decide | the runner does it | Break each chosen law in a throwaway clone: is anything said? |
| `rehearse-dock` | decide | the runner does it | Install the other system in five copies of this workspace and count what is lost. |
| `dock-for-real` | do | a gate | Install it for real, now that the rehearsal lost nothing. |
| `shortlist-skills` | check | the runner does it | Search the brain's library for skills that fit this job, with what each would cost. |
| `borrow-skill` | do | a gate | Pick one skill and borrow it for this job only. |
| `use-loan` | do | you | Open the borrowed skill and do the job the way it says. |
| `settle-loan` | decide | the runner does it | Did it earn its place? Keep it typed only, or send it home. |
| `read-tide` | decide | the runner does it | Pair the files two repos share and say which side moved. |
| `rule-tide` | think | a gate | Decide for each pair which side crosses, and merge the forked ones by hand. |
| `cross-over` | decide | the runner does it | Try every ruling in copies of both repos: does each file still parse and pass its own test there? |
| `deal-pairs` | think | a gate | Write the bet, the jobs and their hidden graders, and have the sides dealt by lot. |
| `play-pairs` | do | a gate | Each side of each job is played by a helper started clean, one with the workflow and one without. |
| `call-match` | decide | the runner does it | Grade every folder blind, open the seal, and say better, worse, tie or too few. |
