---
name: flow-blocks
description: "The standard for flow blocks: small steps of Claude's work stacked into flows. Use to run, read or write a block or flow file, or when the user names a flow, a block, flow.py, an inspire loop or a finale."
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
| `zoom [FLOW] [DEPTH]` | the flow as one block (0), its parts (1), their parts (2); without a name, the run that is on and where it stands |
| `next` / `status` / `log` | the current block / where the run is / every step done |
| `done [--exit E] [--note TEXT]` | records the current block and prints the next one (decide blocks need `--exit`) |
| `next --again` | the runner's own step broke and is mended: the same step once more |
| `stop --note WHY` | ends a run before its end, and says why; it is never called done |
| `works` / `pick "plain words"` | the 21 proven workflows / the one for these words, or none (no model) |
| `then` | starts the flow the finished run offered |
| `result` / `audit` | the run on one phone screen / is its log whole (hash chain, frozen files) |
| `lessons` / `learn "TEXT"` | what earlier runs learned in this repo / one more line |
| `drive FLOW --model haiku [--max-usd N]` | runs each block headless with `claude -p`, one session, stops at the $ cap (500 when none is given) or the end |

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
skill: tdd                    skills that help with it (comma list; may be left out)
run: works red_lock green     the runner does this block itself, with this command (or: gate:, never both)
guards: secrets.write, Edit(src/*)   on duty during this step only (comma list; may be left out)
gate: works red_lock case     the runner runs this when you say done; red refuses the done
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

A loop that reaches max without its exit logs `loop max` and the run goes on after it (`else=stop` ends the run instead). Every loop needs both
`max` and `until`, and the until block must be a decide block inside it.

A decide step may end the whole run: `search-first stop=exists` (or `stop=a|b`). When it takes one of those exits,
the run's status becomes `ended: <block> -> <exit>` and no later step runs. Use it where going on would waste or
harm: building what exists, fixing what nobody can see, publishing what failed its gate. `check` refuses `stop=`
on a block that is not a decide block, or an exit the block does not have.

## Gates: the runner holds the evidence

A command in `run:` or `gate:` prints `EXIT: <name>` as its last line, or exits 0 (first exit) or 1 (second). Anything else is
a BROKEN check: the run stays where it is, never a pass. The command gets FLOW_DIR, FLOW_REPO, FLOW_GOAL and FLOW_VARS; its
output is kept in `{dir}/out/` with its hash. `works NAME STEP` is `works/NAME.py STEP` beside `flow.py`. Three red gates on one
step end the run and name the deciding check. A file a check froze (`{dir}/frozen.json`) turns every later gate red when it changes.

More header lines a flow may have: `when:` (what a person would say: the chooser reads it), `why:`, `leaves:`, `skills:`,
`needs: target the file` (asked for with `--set target=...`), `vars: n=7 base=HEAD` (defaults) and
`then: clean-diff: why; other k={v}: why` (offered at the end). A check that found work for another flow writes `{dir}/next.json`;
when the run ends well that flow starts by itself, three links at most (`run --alone` keeps a run to itself).

## Guards that come and go with a step

`guards:` in a block, at the head of a flow (all its steps, also when another flow `use`s it), or `guards="..."` on a step, `loop` or `use`
line. They add up. Each is a piece of GithubMaster (`secrets.write`) or a rule for what may not be done: `Edit(src/*)` (redirects, rm, mv,
cp and sed -i too, but not what a program such as python or a formatter writes), `Read(x)`, `Bash(git push:*)`, or a tool's name (`WebFetch`).
Paths are inside the project and `*` is the only wildcard; `check` names a rule that cannot hold. They act from the moment the step begins to its `done`, and nothing is written into the project.
The kit flow.guards is the hook that asks them: `python {{GHM}}/loadout/kits/guide/flow/flow.guards/install.py <repo>`, once, then a new
session. Without it `run` refuses a flow with guards; `run --unguarded` goes without and says so at every step and on the card. A guard's refusal names the `flow.py stop --run ID` that ends its run. A piece that
needs files of its own in the project (gate.base) cannot stand for one step. Example: `zoom rebuild-ghm 2`.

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

`flow.py list` prints every block and flow, one line each; the same as tables, `{{GHM}}/loadout/skills/flow/flow-blocks/LIBRARY.md`.
The 21 proven workflows (`flow.py works`): what starts each, what it left on a real job, what it costs: `WORKS.md` beside it.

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

## When

The standard for flow blocks - small steps of Claude's own work (inspire, work, first-hand, save-gate, ...) stacked into flows the way stacks list pieces. Use to run a flow, to read or write a block or flow file, or when the user names a flow, a block, flow.py, an inspire loop, or a finale.
