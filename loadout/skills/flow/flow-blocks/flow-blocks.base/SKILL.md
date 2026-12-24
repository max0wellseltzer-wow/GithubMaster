---
name: flow-blocks
description: The standard for flow blocks - small steps of Claude's own work (inspire, work, first-hand, save-gate, ...) stacked into flows the way stacks list pieces. Use to run a flow, to read or write a block or flow file, or when the user names a flow, a block, flow.py, an inspire loop, or a finale.
---

# Flow blocks: the standard

A **block** is one step of work with a clear end: think, do, check, decide, play, or carry. A **flow** is a list
of blocks, with bounded loops, that can `use` another flow, the way a stack can hold another stack. One runner,
`flow.py`, keeps the place, fills the blocks in and logs each step. To build a new flow, follow `flow-blocks-sop`.
Flow blocks are one session's own steps. Many agents at once is a Workflow tool script instead: check one with
`python {{GHM}}/workshop/build/flowGHM.py check <name>` before it spends a token.

Runner: `python {{GHM}}/loadout/skills/flow/flow-blocks/flow.py <command>`, run from the repo you work in.

## Commands

| Command | Does |
|---|---|
| `list` | every block and flow, one line each (kind, rough turns, what it does) |
| `show NAME` | one block or flow, whole |
| `check [FLOW]` | blocks exist, loops have max and a reachable until, decide blocks have exits, no `use` cycle; exit 1 names each fault |
| `compose NAME a b ... --loop "x y gate" --max 5 --until gate:pass --then "p q"` | writes `.claude/flow/flows/NAME.flow` and checks it; `use:other` stacks a flow |
| `run FLOW [--goal TEXT] [--dry]` | starts a run and prints the first block; `--dry` prints the plan and its price and writes nothing |
| `next` / `status` / `log` | the current block / where the run is / every step done |
| `done [--exit E] [--note TEXT]` | records the current block and prints the next one (decide blocks need `--exit`) |
| `drive FLOW --model haiku --max-usd N` | runs each block headless with `claude -p`, one session, stops at the $ cap or the end |

The loop: `run`, do what the block says, `done --note "..."`, do the next block, and so on until it says done.

## Block file: `blocks/<name>.md`

```
---
name: inspire                 the file name, kebab-case
kind: think                   think | do | check | decide | play | carry
does: one line
in: goal, last                what it reads (comma list)
out: LANDED.md                files it leaves in the run folder {dir} (comma list; may be empty)
exits: pass, fail, drop       decide blocks only, and they must have them
cost: 2                       rough turns
---
The instructions, in plain words. The runner fills {goal}, {round}, {last}, {dir}, GithubMaster's path and any argument.
```

Flat `key: value` lines only, no YAML. Kinds: **think** changes no file; **do** changes the work; **check**
measures and reports; **decide** picks an exit; **play** uses the built thing for real; **carry** moves what was
learned to the owner or the next session. `{last}` is the step before: its block, exit and note.

## Flow file: `flows/<name>.flow`

```
# a comment
goal: what done looks like            (run --goal overrides it)
budget: steps=30 usd=5                most blocks in the run; most $ for drive
ask-once
use inspire-loop                      stacks the other flow's steps here (its goal and budget are ignored)
loop max=5 until=save-gate:pass|drop  indented body; leaves early on that block's listed exit
  inspire
  work
  first-hand on="the CLI"             a block may take key=value arguments: {on} in its body
  save-gate
handoff
```

A loop that reaches max without its exit logs `loop max` and the run goes on after it. Every loop needs both
`max` and `until`, and the until block must be a decide block inside it.

A decide step may end the whole run: `search-first stop=exists` (or `stop=a|b`). When it takes one of those exits,
the run's status becomes `ended: <block> -> <exit>` and no later step runs. Use it where going on would waste or
harm: building what exists, fixing what nobody can see, publishing what failed its gate. `check` refuses `stop=`
on a block that is not a decide block, or an exit the block does not have.

## Where things live

- The library: `blocks/` and `flows/` beside `flow.py`. The owner's own: `<repo>/.claude/flow/blocks/` and
  `<repo>/.claude/flow/flows/`; same name wins over the library.
- A run: `<repo>/.flow/<run-id>/state.json` (the place) and `log.jsonl` (one line per step: block, exit, round,
  outputs, missing, note, usd, time). `.flow/` holds a `.gitignore` that ignores it all. `.flow/current` names the
  run that `next` and `done` act on. A declared `out` file not in the run folder is logged as missing.

## Drive (unattended)

`drive` runs each block as one `claude -p --output-format json` call, the first new and the rest `--resume` the
same session, each with `--max-budget-usd` set to what is left and `--permission-mode acceptEdits` (file edits
pass; shell commands follow the repo's settings, so approve them first with `ask-once`). A decide block must end its reply with
`EXIT: <name>`; without it the run stops, it never guesses. It stops at the end, the $ cap, or the step budget.

## The library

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
| `merge-self` | carry | merge it yourself when Max asked: immediate (before CI) after Claude's check, else on READY |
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

Which to reach for: a session opens, `pickup`. A new tool, guard or check, `forge`. Something broke or a session
erred, `fix`. A quiet hour, `undone-sweep` or `stale-claims`. PRs piling up, `land-prs`. A big ask, `bursts`.
A thing people will use (a plugin, a skill, an app), and no idea what to improve next: `discover`.

## Bursts: a big ask, one subject at a time

`run bursts --goal "<the ask>"` is the flow protocol. `split` cuts the ask into `.flow/plan.md`; each block then
gets a `dream` (one sentence on what would make it great), one `burst` (a helper given only the block's brief:
the ask, the map, the block, the last block's hand-back, the dream's angle) and a `blind-judge` (a read-only helper that
did not make it; two retries, then the owner). `evolve` keeps each run, so the next split learns. The plan,
briefs and hand-backs are `flow_split.py` (`{{GHM}}/loadout/kits/guide/flow/flow.split/`); its hook, installed by
the flow.split kit, asks for the split on a big prompt and holds bursts and judges to their last lines.

End every long session with `use finale` (or `run finale`), once every other assignment has succeeded.
