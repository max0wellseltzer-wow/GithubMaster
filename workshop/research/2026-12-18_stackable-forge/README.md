# The stackable forge: the fittest setup, eleven new ways to change a piece, and what was bred (2026-12-18)

Asked by Max (2026-12-18): find the best preset or stackable combo to load into every session, then breed, mutate,
hybridize and brainstorm new stackables "far superior in quality and in savings", with "11 other methods you must
make up for mixing and matching new stackable and context mods AND flowblocks. but mostly thru manipulating and
expanding the utility and functionality range of stackables". Then: "failure is okay ... You don't need do actually
reach any improvements". Then: "apply are best and fittest setup", and "what else can we automatically apply to
sessions ... Apply literally everything like that".

Nothing below is benched. Every claim of a saving is a bet until a row in usage.txt says otherwise.

## 1. The fittest setup that exists (no model runs; GHM's own tools)

| Preset | `soupGHM.py proven` (rows beside bare) | soup fitness | Held-out three-session exam (2026-12-17) |
|---|---|---|---|
| `bone-ledger` | PROVEN: 6 runs, 0.53x bare's cost, +28.6 RIGHT points (1 cell) | **+1.71** | 7, 9, 7 paired with bone-layers at 0.76x its cost |
| `bone-layers` | PROVEN: 6 runs, 0.61x, +28.6 | | 9, 9, 9 at 512k tokens (bare 1,097k) |
| `lean-bone` | PROVEN: 53 runs, 8 cells, 0.60x, +16.0 | | 9, 9, 7 |
| `x-apex` | PROVEN: 127 runs, 11 cells, 0.42x, +6.6 | +0.88 | 7, 7, 7 (quits early) |
| `spark-long` | PROVEN: 42 runs, 3 cells, 0.44x, +24.2 | +0.08 | 9, 9, 9 at 934k |
| `soup-champion` | PROVEN: 10 runs, 0.59x, +8.6 | | 9, 9, 9 at 1,108k |
| `lean-long` | PROVEN: 198 runs, 22 cells, 0.66x, +1.3 | | |
| `frugal` | NOT PROVEN: 0.87x, -23.8 | | |

`bone-ledger` (lean-bone plus the ledger start layer) stays the fittest: the soup ranks it first, and GHM's
existing six crossing operators (`soupGHM.py cross bone-ledger spark-long`, `... x-apex`) bred no child that beats
it: 9 OUT (too far from anything benched to price), 3 HITCHHIKER (the edge came from a gene priced with its family).
The soup can add or drop a piece only whole. That is why the methods below work on a piece's range instead.

## 2. The meta piece: `flow.mod` (loadout/kits/guide/flow/flow.mod)

One piece that changes what the pieces installed before it do, without touching them. It rewires their hooks in
`.claude/settings.json` through `flow_mod.py`, keeps the rules in `.claude/hooks/flow-mod.json`, and `--undo` puts
every hook back. Both selftests check every method below. Methods 1 to 9 act on another piece's hook; 10 and 11 are
flow.mod's own hooks.

| # | Method (made up here) | Option | What it changes in a piece |
|---|---|---|---|
| 1 | phase gate (epigenetic switch) | `after:N`, `before:N` | on only past / before ~N transcript tokens |
| 2 | receptor tuning | `tool:RE`, `cmd:RE`, `prompt:RE` | on only for the tool calls or prompts it is about |
| 3 | refractory period | `once`, `every:N` | once a session, or every Nth event |
| 4 | dosage | `cap:N` | what it says cut to N characters |
| 5 | inversion | `soften`, `harden` | a wall becomes a hint; a hint becomes a wall |
| 6 | habitat polymorph | `files_over:N`, `files_under:N` | on only in big / small repos: two pieces take turns |
| 7 | apoptosis | `die:N`; `flow_mod.py census` | a hook that has said nothing for N sessions stops running |
| 8 | chimera fusion | `--fuse <Event>` | one event's hooks as one process; duplicate lines said once |
| 9 | quorum sensing | `--quorum k:a\|b\|c=say` | signal hooks heard only when k of them agree |
| 10 | transposon (flow blocks) | `--jit <Event>~<regex>=<line>` | a preset step leaves the start text, said once when it matters |
| 11 | Lamarckian imprint | on by default | a session's waste (a rerun, a file re-read) becomes a lesson at the next start |
| +1 | ectopic graft | `--graft <text>=<Event>:<spec>` | a hook also runs on another event (the start ledger said again late) |

A preset names a piece's options split on spaces, so a preset writes `flow.mod --recipe <name>`, and the arguments
live in `flow.mod/recipes/<name>.json`. `Event@text` limits a wrap to one event.

## 3. What was bred (loadout/presets/experiments/drafts/forge-*.json)

| Preset | Kind | Parent | The bet |
|---|---|---|---|
| `forge-max` | applied (Max) | bone-ledger | plus every priced piece bone-ledger lacked: compact.indra (+16.5 RIGHT priced, one of three code RECEIPTs), memory.recipes (-10.7%, +12.9), stop.decider (-11.9%), packet.handbrief (-19.4%); plus forge-ledger's flow.mod |
| `forge-ledger` | logical | bone-ledger | two situational steps leave the start text (said once, at the first test run or library prompt); lessons from waste. Same answers, a smaller prefix on every request |
| `forge-tide` | logical | forge-ledger | the owner's ledger said again on a prompt past ~100k tokens, every 12th, capped at 4,000 characters. Rulings hold late in long sessions |
| `forge-quorum` | logical | forge-ledger | budget.meter, .thermostat, .tide behind a quorum: a fresh-start nudge only when two signals agree. Bench plan item (3) from the other side |
| `forge-chimera` | wild | bone-ledger | start hooks fused, fractal's card dosed to 1,200 characters, the atlas only under 400 files and graphify freshness only over |
| `forge-prune` | wild | bone-ledger | start checkers die after 4 silent sessions |
| `forge-soft` | careless | ship-guarded | every guard a hint, not a wall: do walls buy quality or only retries? |
| `forge-iron` | careless | bone-ledger | rtk's hint hardened into a wall; fractal's card dosed to 800 |

Left out of forge-max: index.defs (-23.7% priced), which needs the dupes.graph write guard that bone-ledger leaves out.

## 4. Applied (Max: "apply are best and fittest setup", then "apply literally everything like that")

- `everywhereGHM.py`: DEFAULT is `forge-max` (was bone-ledger); bone-ledger, bone-layers, soup-champion, frugal and
  sure-quality folders move to it at their next start. This container: `everywhereGHM.py on forge-max`.
- GithubMaster's own preset: forge-max (local apply here; `.claude/preset.txt`, `.claude/preset.md` tracked). It
  keeps the CLAIMS line the constitution asks of this repo's preset (articles 1 and 16).
- Found while applying: `doctorGHM.py` called the deliberate `tools.core --no-agents` deny a fault, and every
  lean-bone, bone-ledger and forge-max session started with 425 bytes of that false alarm. It no longer does (a
  selftest case holds it).
- Checked: `physiotherapistGHM.py --prefix --preset forge-max`: 8 start hooks, 0 vary between starts (no
  prompt-cache miss at start).
- Back to the proven default: `python -B loadout/presets/everywhereGHM.py on bone-ledger`.

## 5. Runs that would settle it (none bought)

Each is a paired run on one copy (the 2026-12-13 rule: no winner from cells that never shared a copy).
1. forge-max vs bone-ledger, headroom-exam haiku, 6 runs each: does the default keep its 6/6 RIGHT at under 0.53x bare?
2. forge-max vs bone-ledger, the held-out three-session exam (`2026-12-17_start-layers/heldout`), haiku, 3 runs.
3. forge-ledger vs bone-ledger, start tokens only (`startctx.py`): the transposon's saving per request, no grading needed.
4. forge-tide vs forge-ledger on a long-task sheet (none fits yet; bench plan item 3 needs one too).
5. forge-soft vs ship-guarded on a sheet that trips guards: RIGHT and turns.

## 6. First bench round: void (2026-12-18, 09:50-10:18 UTC)
All six forge-max headroom rows (usage.txt 10986-10991) were WRONG, and none of them measures forge-max. Because forge-max
was the default and not yet proven, doctorGHM told each exam copy `python /home/user/GithubMaster/loadout/doctorGHM.py .`.
Haiku followed that whole path into the real GHM, did the exam there, and the grader read the copy, which nobody had touched.
bone-ledger's RIGHT rows were run at 08:xx, when the doctor said nothing. Fixed in bfb5df82: `doctorGHM.tool_path` now names
`loadout/<tool>` inside a GHM copy. The leaked answers were taken out of the main folder (saved to
/tmp/usageGHM-leaked-exam-answers.diff). With no `base`, an exam sheet copies the working tree, so a dirty main folder spoils
later copies. Rows written after 10:18 count; rows before it do not.

## 7. Result (2026-12-18, 20:36-21:24 UTC): forge-max PROVEN
After the void rows, forge-max had 7 clean headroom runs (haiku): 6 RIGHT, 0.502x bare's cost, +14.3 RIGHT points
(`soupGHM.py proven forge-max`). bone-ledger on the same cell: 8 runs, 0.531x, +28.6 points. forge-max costs about 5% less
and is 14 points less right; on 7 runs against 8 the gap is wide, but only one of its runs was wrong. It passes the
default's bar, so it stays the default. A second exam would show which of the two really fits better.
