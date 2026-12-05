type: task (the frontier: five items, one session; status and next steps are below)
status: open (items 1-5 built and checked on branch w-frontier, not pushed; three steps belong to the integrator, see "Next decider")
blocked-by: none
files: `workshop/bench/claimGHM.py`, `workshop/bench/x22GHM.py`, `workshop/bench/receiptsGHM.py`; `first-whole-preset/MAP.md` (rewritten sections); `TESTS.md` (two lines)

# 25-the-frontier: the map made true, a claims board, the x22 arms, receipts by code, the proof queue

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

Why: nobody owned the frontier. MAP.md was last changed 2026-11-25; on 2026-11-24 two sessions built one ticket twice.
This ticket owns the map's frontier (MAP.md, TESTS.md) and adds the board that stops a repeat. Spend: $0. No model
run. Every number below is printed by a command run in this session, or quoted from the file named beside it.

## Results at a glance

| Item | State | The number, or the reason |
|---|---|---|
| 1. MAP.md made true | done | 11 decision lines in MAP.md Decisions so far (was 24, recounted 2026-12-04); 26 frontier rows; 2 TESTS lines fixed |
| 2. Claims board | done, selftest 18 of 18 | `workshop/bench/claimGHM.py`; 3 mutations, each fails; SessionStart line not wired (integrator) |
| 3. x22 arms | done | 6 of 61 presets have rows (not about 60); 6 arms, 1 session each, all right; results 0, leads 6 |
| 4. Receipts by code | done, selftest 7 of 7 | 128 pieces: RECEIPT 1, COSTS 2, no receipt yet 33, never run 92; 12 disagreements with the hand list |
| 5. Proof queue | done | 52 lines, 270 sessions, $67.32 upper bound: 43 lines on a haiku headroom sheet, 9 on a sonnet wide sheet |

## 1. The map made true

Read: every ticket 01-23 for its status line; 19-23 for their headline tables and next steps; the handoffs of
2026-11-25 (five) and 2026-11-27 and 11-28 (two). From them: 04:50 "Waiting on Max" (merge PR 18, Exa credits); 05:06
"Max's" (lean-long's caveman and context7, ticket 12, connectors to sign in); 04:53 "Open, and whose" (the great
loadout, the STATS.md refresh on the PC, brain's 54 MB catalogue).

Changed in `first-whole-preset/MAP.md`:
- "Decisions so far": one line for each closed or resulted ticket, with its number and what its records call it.
- "Not yet specified (the frontier)": a table of every open ticket and its next decider, taken from the ticket's own
  next-step text. Where a ticket has none, the table says so.

Changed in `TESTS.md`: two lines that ticket 17's own tables contradict. Both said "not run"; ticket 17 ran them:
- `[hybrids]`: the 8 cross-* presets ran in the contest, 1 to 3 runs each, -32% to +9% against bare on the wide task.
- `[heirs]`: the 6 heir-* presets ran: heir-all-trimmed -37% (5 of 5), heir-start-small -28% (5 of 5), heir-all-early -30%
  (3 of 3), heir-long-dry -26% (3 of 3), heir-all-short -42% but 4 of 5 right (out by rule 3), heir-sutra-recipes -4%.

Records that disagree with the code. Not fixed here, because they sit in other tickets:
- The receipt rule. `benchGHM.py` `rent` replaced "every run without costs more than every run with" by a dealt-chance
  test on 2026-11-27 (its docstring: Max, 2026-11-27: "Yes replace that rule"). TESTS `[rule-win]`, and tickets 16,
  17, 21-e0, 21-preset, 23-every-saver-saved still state the old rule. Re-read today under the new rule, the contest
  winners stay RECEIPT: race-short's chance of a split this far is 0.0001 and lean-long's 0.0, against a bar of 0.05
  (6 race-short sonnet rows and 9 lean-long sonnet rows on `wide-exam.toml c8fc1f123a30`, against 10 bare sonnet rows).
- The headroom task. TESTS `[headroom]` and ticket 23-the-80-playbook give bare haiku 6 of 10 on sheet
  `783ddb2e9482`. `workshop/bench/usage.txt` has no row with that label (0 of 3457). The figure cannot be checked
  from the rows. The queue below does not use it.
- Statuses. 17-the-contest says "open ... no entry has a bench row yet" over a body with the results; 21-e2 says
  "run"; 21-e45, 21-preset, 22-levers and 21-the-usage-program have no status line.

## 2. The claims board

Search first. `claimed by` appears in `workshop/vaults/wayfinder/VAULT.md` (the form line) and in six 2026-11-17 handoff
files; no code reads a claim. No file, hook or piece claims work. `memory.changelog`'s `changelog.py` exists
(`loadout/kits/remember/memory/memory.changelog/changelog.py`): one locked write per change, a `check` that refuses a
broken file. It fits, and the board is written through it.

Piece or bench tool? A bench tool. A piece is installed into a user's workspace; only GithubMaster's own sessions
(its cloud worktrees) build tickets, so no workspace needs the board. The bench already holds GithubMaster's own tools
(`evolveGHM.py`, `checkupGHM.py`), and the claims sit beside them.

`workshop/bench/claimGHM.py`:
- `claim <what> --session <id> --branch <b>`: refused while another session holds a fresh claim, here or on any
  fetched remote branch. A stale claim (8 hours; `--hours`) may be taken.
- `release <what> --session <id>`: only the holder releases, or anyone once the claim is stale.
- `list [--remote]`: open claims, newest first; a stale one is marked STALE and never deleted.
- Board: the file `CLAIMS.md` in the wayfinder vault (made on the first claim), in changelog's codebook form. Each change is one locked write with its old
  value and reason in the log. The file does not exist yet; the first `claim` makes it.
- Only what is pushed is shared. `claim` and `list` run `git fetch origin` (20 s at most; if it fails they use the
  local board and say so), then read every remote branch's copy of the board with `git show`. The latest claim on an
  item wins.

The SessionStart line (for the integrator; sessions cannot edit `.claude/settings.json`). Under `"SessionStart"`:

```json
{"hooks": [{"type": "command", "command": "python -B \"$CLAUDE_PROJECT_DIR/workshop/bench/claimGHM.py\" list --remote", "timeout": 60}]}
```

Measured: `list --remote` on this clone takes 0.8 s and prints `open claims: none`.

Selftest: `python -B workshop/bench/claimGHM.py --selftest`: 18 checks, all ok. The remote-board check builds a real git
repo in a temp dir and reads a claim from a remote ref. Quality floor, written before testing (in the module's
docstring): a second session's claim on a fresh item is refused each time the selftest asks; a stale claim can be
taken again and is listed STALE; release by a session that holds no fresh claim is refused; the board passes
changelog's `check` after every write; a claim on another branch is read by `list --remote`.

Mutations, each in a scratch copy outside the repo; each makes the selftest exit 1:
- M1, the refusal of a second fresh claim removed: 3 checks FAIL.
- M2, claims never go stale: 3 checks FAIL.
- M3, release never checks the holder: 1 check FAILs.
The same three kinds of mutation on the other two tools also fail: x22GHM (a second pass is not a new run; a WRONG row
counts as right; a run's cost is its first phase only; 1 check each) and receiptsGHM (the MIXED rule removed; the
never-run rule removed; group rows isolate a piece; 1 check each).

What it cannot stop:
- A session that never fetches or pulls sees its own clone's board. `claim` fetches itself, best effort; a session
  offline cannot.
- Two sessions that claim one item before either has pushed: both succeed; the second sees the first at its next fetch.
- A session that dies holding a claim: it is STALE after 8 hours, shown, and released by anyone who takes it.
- Two branches that each edit `CLAIMS.md` conflict when merged; changelog's `check` refuses a broken result, so a person
  resolves the conflict by hand.
- Nothing makes a session read the list. Only the SessionStart line puts it in front of the session.

## 3. The x22 arms

Premise checked first. The ticket said about 60 presets have rows in `usage.txt`. `loadout/presets/experiments/x22/`
holds 61 presets; six of them have rows (x22-caps-tight, x22-effort-low, x22-effort-medium, x22-nocards,
x22-think-off, x22-tools-min). The other 55 have none, and no x22b-* preset has one. The count comes from
`python -B workshop/bench/x22GHM.py`.

Each of the six arms is one session through the sheet's ten phases (`long-cloud-exam.toml 7f09ee25c74e`, sonnet,
`long-cloud` questions 1 to 10). No bare row exists on that sheet and model, so bare is not the comparison. The base
is lean-long, which has three sessions there. Each x22 preset is lean-long with one change, as its `for` line says.

sheet `long-cloud-exam.toml 7f09ee25c74e`, model sonnet; base = lean-long (3 runs, median $0.7919, range $0.7497-$0.8192); no bare row on this sheet and model

| arm | runs | right | median run $ | range $ | vs base median | paired vs base (sign test) | verdict |
|---|---|---|---|---|---|---|---|
| x22-think-off | 1 | 1/1 | 0.7246 | 0.7246-0.7246 | -8% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |
| x22-effort-low | 1 | 1/1 | 0.7512 | 0.7512-0.7512 | -5% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |
| x22-nocards | 1 | 1/1 | 0.7865 | 0.7865-0.7865 | -1% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |
| x22-effort-medium | 1 | 1/1 | 0.7917 | 0.7917-0.7917 | -0% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |
| lean-long | 3 | 3/3 | 0.7919 | 0.7497-0.8192 | +0% | none | base |
| x22-caps-tight | 1 | 1/1 | 0.8107 | 0.8107-0.8107 | +2% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |
| x22-tools-min | 1 | 1/1 | 1.1423 | 1.1423-1.1423 | +44% | TIE, p = 1.0000 | LEAD (too few runs or ranges touch) |

Read:
- Results: none. The rule needs three runs a side, and only the base has three.
- Leads: all six. Their session totals sit near lean-long's ($0.7497-$0.8192). x22-think-off ($0.7246) and x22-tools-min
  ($1.1423) fall outside it; tools-min was split into two processes (4 and 6 phases), and its cost includes a second start.
- The paired sign test (`benchGHM.paired`, 10 phases) is TIE on all six, p = 1.0.
- The five cheapest, across all twelve arms on the sheet, are x22-think-off, cross-long-helper, x22-effort-low, lean-deep
  and lean-lang ($0.7246 to $0.7864). Two of them lie below lean-long's three-run range. Their preset steps share ten
  pieces (deny.base, tools.lean, rtk.base, plugins.lean, compact.window, cache.keep, packet.state, subagents.base,
  trim.pointer, compact.base), but every lean-long-family preset carries those, so the shared set names no lever.
  Among the x22 arms only, the five cheapest are think-off, effort-low, nocards, effort-medium and caps-tight; four of
  them keep the cards and graph. What they have in common is that they are one session each, with the same right
  count; no cost difference between them is measured.

Weakest point: one session per arm, one sheet, one model, and no bare row there. None of these rows can be a result.

## 4. Receipts by code

`workshop/bench/receiptsGHM.py` derives each piece's standing from `usage.txt` alone. It imports `rent` from benchGHM
(the bench's own leave-one-out rule, not a copy) and the universe from `benchGHM.pieces()`: 128 installable pieces.

- RECEIPT: an isolated `<preset>~<piece>` comparison says the piece saves, and no isolated one says it costs.
- COSTS: the reverse.
- no receipt yet: named by rows (alone, or inside a preset's rows) but not decided alone. MIXED (RECEIPT on one question,
  COSTS on another) is counted here.
- never run: no row names it, alone or inside a preset with rows.
- A group row (two or more pieces removed at once) is counted under "in a group" and decides nothing.

Counts (`python -B workshop/bench/receiptsGHM.py`): RECEIPT 1, COSTS 2, no receipt yet 33, never run 92, total 128.
The one RECEIPT is `packet.state`, and it rests on one phase of two: phase 2 is 4 of 4 right and RECEIPT, phase 1 is no
receipt yet. A stricter rule (every phase) would call it no receipt yet.

| piece | standing | why | isolated rows (leave-one-out) | in a group | rides in (presets with rows) |
|---|---|---|---|---|---|
| packet.state | RECEIPT | - | 4 | 0 | 90 |
| reads.fence | COSTS | - | 2 | 0 | 5 |
| reads.once | COSTS | - | 3 | 0 | 5 |
| cache.keep | no receipt yet | not decided alone | 1 | 0 | 92 |
| compact.base | no receipt yet | only inside preset rows | 0 | 0 | 87 |
| compact.indra | no receipt yet | only inside preset rows | 0 | 0 | 6 |
| compact.window | no receipt yet | only inside preset rows | 0 | 0 | 9 |
| deny.base | no receipt yet | only inside preset rows | 0 | 0 | 89 |
| deny.tools | no receipt yet | only inside preset rows | 0 | 0 | 2 |
| fractal.base | no receipt yet | only inside preset rows | 0 | 0 | 92 |
| fractal.herdr | no receipt yet | only inside preset rows | 0 | 0 | 6 |
| fractal.rules | no receipt yet | only inside preset rows | 0 | 0 | 88 |
| graphify.base | no receipt yet | not decided alone | 1 | 1 | 88 |
| graphify.base+map | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| graphify.nomcp | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| memory.recipes | no receipt yet | only inside preset rows | 0 | 0 | 7 |
| packet.delta | no receipt yet | only inside preset rows | 0 | 0 | 2 |
| packet.handbrief | no receipt yet | only inside preset rows | 0 | 0 | 3 |
| packet.receipts | no receipt yet | only inside preset rows | 0 | 0 | 2 |
| plugins.lean | no receipt yet | only inside preset rows | 0 | 0 | 94 |
| plugins.on | no receipt yet | only inside preset rows | 0 | 0 | 43 |
| reads.outline | no receipt yet | not decided alone | 2 | 0 | 5 |
| recall.focus | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| rtk.base | no receipt yet | not decided alone | 1 | 1 | 80 |
| run.lean | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| skills.forced | no receipt yet | only inside preset rows | 0 | 0 | 11 |
| skills.lang | no receipt yet | only inside preset rows | 0 | 0 | 17 |
| subagents.base | no receipt yet | only inside preset rows | 0 | 0 | 88 |
| subagents.lean | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| tools.core | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| tools.lean | no receipt yet | not decided alone | 1 | 0 | 102 |
| tools.unused | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| trim.diff | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| trim.pointer | no receipt yet | not decided alone | 1 | 0 | 96 |
| trim.quiet | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| trim.shell | no receipt yet | only inside preset rows | 0 | 0 | 1 |
| bisect.gallop | never run | - | 0 | 0 | 0 |
| breaker.trip | never run | - | 0 | 0 | 0 |
| budget.bill | never run | - | 0 | 0 | 0 |
| budget.cap | never run | - | 0 | 0 | 0 |
| budget.count | never run | - | 0 | 0 | 0 |
| budget.fresh | never run | - | 0 | 0 | 0 |
| budget.lean | never run | - | 0 | 0 | 0 |
| budget.meter | never run | - | 0 | 0 | 0 |
| budget.price | never run | - | 0 | 0 | 0 |
| budget.window | never run | - | 0 | 0 | 0 |
| cache.handoff | never run | - | 0 | 0 | 0 |
| cache.lint | never run | - | 0 | 0 | 0 |
| cache.probe | never run | - | 0 | 0 | 0 |
| caveman.core | never run | - | 0 | 0 | 0 |
| caveman.gate | never run | - | 0 | 0 | 0 |
| caveman.later | never run | - | 0 | 0 | 0 |
| caveman.sub | never run | - | 0 | 0 | 0 |
| compact.drop | never run | - | 0 | 0 | 0 |
| compact.probe | never run | - | 0 | 0 | 0 |
| compact.rejected | never run | - | 0 | 0 | 0 |
| compact.seal | never run | - | 0 | 0 | 0 |
| doctor.base | never run | - | 0 | 0 | 0 |
| dupes.clones | never run | - | 0 | 0 | 0 |
| dupes.graph | never run | - | 0 | 0 | 0 |
| dupes.hooks | never run | - | 0 | 0 | 0 |
| fractal.obsidian | never run | - | 0 | 0 | 0 |
| gate.base | never run | - | 0 | 0 | 0 |
| goal.line | never run | - | 0 | 0 | 0 |
| graphify.base+repos | never run | - | 0 | 0 | 0 |
| graphify.cloud | never run | - | 0 | 0 | 0 |
| herdr.verbs | never run | - | 0 | 0 | 0 |
| index.bloom | never run | - | 0 | 0 | 0 |
| index.chunk | never run | - | 0 | 0 | 0 |
| index.cold | never run | - | 0 | 0 | 0 |
| index.count | never run | - | 0 | 0 | 0 |
| index.defs | never run | - | 0 | 0 | 0 |
| index.hash | never run | - | 0 | 0 | 0 |
| index.trigram | never run | - | 0 | 0 | 0 |
| layout.project | never run | - | 0 | 0 | 0 |
| ledger.cite | never run | - | 0 | 0 | 0 |
| ledger.record | never run | - | 0 | 0 | 0 |
| ledger.warm | never run | - | 0 | 0 | 0 |
| lift.changed | never run | - | 0 | 0 | 0 |
| lift.decider | never run | - | 0 | 0 | 0 |
| loop.cycle | never run | - | 0 | 0 | 0 |
| memory.base | never run | - | 0 | 0 | 0 |
| memory.changelog | never run | - | 0 | 0 | 0 |
| memory.clock | never run | - | 0 | 0 | 0 |
| memory.decay | never run | - | 0 | 0 | 0 |
| memory.errors | never run | - | 0 | 0 | 0 |
| memory.graph | never run | - | 0 | 0 | 0 |
| memory.indra | never run | - | 0 | 0 | 0 |
| memory.tiers | never run | - | 0 | 0 | 0 |
| obsidian.base | never run | - | 0 | 0 | 0 |
| obsidian.base+canvas | never run | - | 0 | 0 | 0 |
| obsidian.base+dash | never run | - | 0 | 0 | 0 |
| project.base | never run | - | 0 | 0 | 0 |
| prototype.base | never run | - | 0 | 0 | 0 |
| reads.search | never run | - | 0 | 0 | 0 |
| rebuild.island | never run | - | 0 | 0 | 0 |
| rebuild.judge | never run | - | 0 | 0 | 0 |
| rebuild.notice | never run | - | 0 | 0 | 0 |
| recall.absent | never run | - | 0 | 0 | 0 |
| recall.ledger | never run | - | 0 | 0 | 0 |
| recall.situate | never run | - | 0 | 0 | 0 |
| recall.sugram | never run | - | 0 | 0 | 0 |
| route.allowance | never run | - | 0 | 0 | 0 |
| rules.base | never run | - | 0 | 0 | 0 |
| savepoint.prompt | never run | - | 0 | 0 | 0 |
| seed.base | never run | - | 0 | 0 | 0 |
| shutdown.stub | never run | - | 0 | 0 | 0 |
| shutdown.stub+ask | never run | - | 0 | 0 | 0 |
| skills.base | never run | - | 0 | 0 | 0 |
| skills.cap | never run | - | 0 | 0 | 0 |
| skills.harness | never run | - | 0 | 0 | 0 |
| skills.shelf | never run | - | 0 | 0 | 0 |
| skills.skeleton | never run | - | 0 | 0 | 0 |
| stop.decider | never run | - | 0 | 0 | 0 |
| sweep.project | never run | - | 0 | 0 | 0 |
| templates.base | never run | - | 0 | 0 | 0 |
| tests.autotest | never run | - | 0 | 0 | 0 |
| tests.prefetch | never run | - | 0 | 0 | 0 |
| tests.syntax | never run | - | 0 | 0 | 0 |
| tools.connectors | never run | - | 0 | 0 | 0 |
| trim.blob | never run | - | 0 | 0 | 0 |
| trim.checkline | never run | - | 0 | 0 | 0 |
| trim.echo | never run | - | 0 | 0 | 0 |
| trim.install | never run | - | 0 | 0 | 0 |
| trim.novel | never run | - | 0 | 0 | 0 |
| trim.paths | never run | - | 0 | 0 | 0 |
| trim.predict | never run | - | 0 | 0 | 0 |
| trim.same | never run | - | 0 | 0 | 0 |

Disagreements with the hand list (ticket 23 sections 1 and 2, and TESTS `[reads]`), `--disagree`:

- cache.keep: by hand `RECEIPT` (23 section 1: 5-minute cache when nobody pauses (race-short -40%, contest)); by code `no receipt yet`
- tools.lean: by hand `RECEIPT` (23 section 1: tool cut); by code `no receipt yet`
- subagents.lean: by hand `RECEIPT` (23 section 1: lean helpers, 5 v 5 haiku); by code `no receipt yet`
- fractal.base: by hand `RECEIPT` (23 section 1: cards before files (with fractal.rules)); by code `no receipt yet`
- fractal.rules: by hand `RECEIPT` (23 section 1: cards before files (with fractal.base)); by code `no receipt yet`
- skills.base: by hand `RECEIPT` (23 section 1: one finder line, lamp); by code `never run`
- skills.lang: by hand `RECEIPT` (23 section 1: the one needed skill installed); by code `no receipt yet`
- recall.focus: by hand `RECEIPT` (23 section 1: focus.py, quality floor NOT met on brain handoffs); by code `no receipt yet`
- budget.fresh: by hand `no receipt yet` (23 section 2: lead (ski rule)); by code `never run`
- compact.seal: by hand `no receipt yet` (23 section 2: lead); by code `never run`
- index.defs: by hand `no receipt yet` (23 section 2: lead); by code `never run`
- lift.changed: by hand `no receipt yet` (23 section 2: lead); by code `never run`

Named causes:
- tools.lean, subagents.lean, fractal.base, fractal.rules, skills.lang, recall.focus and cache.keep: the hand list's
  RECEIPT rests on whole-preset comparisons (lean-long against bare, race-short against bare), on the PC rounds of
  ticket 15, or on a start-size count. The piece's own leave-one-out rows do not decide: tools.lean is 6 sessions with
  and 5 without, $0.16-0.54 against $0.21-0.54, ranges touching.
- skills.base (the lamp, ticket 21-e68): no row names it. Its rows are named `e6-finder` and `e8-*-finder`, so usage.txt
  cannot attribute them to the piece.
- budget.fresh, compact.seal, index.defs, lift.changed: the hand list says lead; no row names them, so never run.
- recall.focus: the hand list says RECEIPT with its quality floor not met on the brain handoffs (ticket 23 says so). The
  rows have no isolated comparison.
- Several arms carry a piece's result without a `~` in their name (`x-no-fractal`, `x-tools-only`, `race-denytools`).
  The rule of this script reads only `<preset>~<piece>`, so those rows count for nothing here. Renaming them is the
  cheap fix.

For the integrator, to add the column to the map generator (not done here; `PIECES.md` is generated and not edited):
1. In `workshop/bench/benchGHM.py`, in the `--map` branch of `main()`, import `receiptsGHM` inside the branch and call
   `receiptsGHM.standing(<the benchGHM module>)`. Import it inside the branch, not at the top: `receiptsGHM` imports
   `benchGHM`, so a top-level import is circular.
2. Build `{short(piece): standing["standing"]}` from it and add a `| receipt |` column to the table `write_map` writes,
   after "in stacks". A start has no receipt: write `-`.
3. Ticket 23 section 1 can then point at that column. Its twelve disagreements above are its to-do list.

Weakest point of this part: the rule reads only `<preset>~<piece>` rows, and the usage file names arms inconsistently
(above), so a piece can be never run here while its result sits in a row named otherwise.

## 5. The proof queue

Every preset in `loadout/presets/use/` and every piece inside them whose standing is not RECEIPT (COSTS is left out: it
is not a proof to run). `ultra-cloud` is COSTS (ticket 21-preset), and `lean-long` is RECEIPT, so both are out; 10
presets and 42 pieces are in.

Decider, for each line: the cheapest sheet and model where (a) bare has at least three sessions, (b) the sheet is not
void (TESTS voids b3d04fd9397b, a0e042b033ff and fd814c2aa64f), and (c) bare is right some of the time but not every
time (headroom: an answer lost would show). A run is a session through the sheet's phases (`x22GHM.runs_of`). The
sessions to run: the preset side and the bare side (five each, less what usage.txt already has on that sheet), and five
removal sessions per piece (`<preset>~<piece>`, less what is there). Cost = sessions x the median bare session on that
sheet. That is an upper bound, since the preset side is usually cheaper.

Totals: 52 lines, 270 sessions, $67.32. On `headroom-exam.toml d4e993eb9037` (haiku, bare 2 of 4 sessions right, median
bare session $0.2058): 33 pieces and 10 presets, 225 sessions, $46.30. On `wide-exam.toml c8fc1f123a30` (sonnet, bare 7 of 10
right, median $0.4671): 9 pieces of lean-long and ultra-cloud, whose presets already ran there, so only their removal
side is new: 45 sessions, $21.02.

| order | item | kind | standing now | sheet | model | bare right (sessions) | median bare session $ | sessions to run | rough $ | note |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cache.keep | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~cache.keep: 5 sessions to run |
| 2 | compact.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~compact.base: 5 sessions to run |
| 3 | compact.window | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~compact.window: 5 sessions to run |
| 4 | deny.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~deny.base: 5 sessions to run |
| 5 | deny.tools | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | solo-recall~deny.tools: 5 sessions to run |
| 6 | dupes.clones | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~dupes.clones: 5 sessions to run |
| 7 | dupes.graph | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~dupes.graph: 5 sessions to run |
| 8 | fractal.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~fractal.base: 5 sessions to run |
| 9 | fractal.herdr | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~fractal.herdr: 5 sessions to run |
| 10 | fractal.obsidian | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~fractal.obsidian: 5 sessions to run |
| 11 | fractal.rules | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lead-helpers~fractal.rules: 5 sessions to run |
| 12 | gate.base | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~gate.base: 5 sessions to run |
| 13 | graphify.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~graphify.base: 5 sessions to run |
| 14 | graphify.nomcp | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~graphify.nomcp: 5 sessions to run |
| 15 | herdr.verbs | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lead-helpers~herdr.verbs: 5 sessions to run |
| 16 | layout.project | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~layout.project: 5 sessions to run |
| 17 | memory.base | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~memory.base: 5 sessions to run |
| 18 | memory.recipes | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-deep~memory.recipes: 5 sessions to run |
| 19 | obsidian.base | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~obsidian.base: 5 sessions to run |
| 20 | plugins.lean | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~plugins.lean: 5 sessions to run |
| 21 | plugins.on | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-talk~plugins.on: 5 sessions to run |
| 22 | reads.outline | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-deep~reads.outline: 5 sessions to run |
| 23 | rebuild.island | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~rebuild.island: 5 sessions to run |
| 24 | rebuild.notice | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~rebuild.notice: 5 sessions to run |
| 25 | rtk.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lead-helpers~rtk.base: 5 sessions to run |
| 26 | rules.base | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~rules.base: 5 sessions to run |
| 27 | skills.lang | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-lang~skills.lang: 5 sessions to run |
| 28 | skills.skeleton | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~skills.skeleton: 5 sessions to run |
| 29 | subagents.base | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-lang~subagents.base: 5 sessions to run |
| 30 | sweep.project | piece | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | ship-guarded~sweep.project: 5 sessions to run |
| 31 | tools.core | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~tools.core: 5 sessions to run |
| 32 | tools.lean | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | lean-bone~tools.lean: 5 sessions to run |
| 33 | trim.pointer | piece | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 5 | 1.03 | deep-read~trim.pointer: 5 sessions to run |
| 34 | deep-read | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 35 | lead-helpers | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 36 | lean-bone | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 37 | lean-deep | preset | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 38 | lean-lang | preset | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 39 | lean-short | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 40 | lean-skeleton | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 41 | lean-talk | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 42 | ship-guarded | preset | never run | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 43 | solo-recall | preset | no receipt yet | headroom-exam.toml d4e993eb9037 | haiku | 2/4 sessions | 0.2058 | 6 | 1.23 | preset side 5, bare side 1; shared by its pieces |
| 44 | compact.indra | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | lean-long~compact.indra: 5 sessions to run |
| 45 | packet.delta | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~packet.delta: 5 sessions to run |
| 46 | packet.receipts | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~packet.receipts: 5 sessions to run |
| 47 | run.lean | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | lean-long~run.lean: 5 sessions to run |
| 48 | subagents.lean | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | lean-long~subagents.lean: 5 sessions to run |
| 49 | tools.unused | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~tools.unused: 5 sessions to run |
| 50 | trim.diff | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~trim.diff: 5 sessions to run |
| 51 | trim.quiet | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~trim.quiet: 5 sessions to run |
| 52 | trim.shell | piece | no receipt yet | wide-exam.toml c8fc1f123a30 | sonnet | 7/10 sessions | 0.4671 | 5 | 2.34 | ultra-cloud~trim.shell: 5 sessions to run |

total: 52 lines, 270 sessions, $67.32 (upper bound: the median bare session on each sheet)

Weakest point: the cost is an upper bound from one bare median per sheet, and every decider is a single task. A
receipt from one task is a lead, whatever the sheet. The haiku headroom sheet has four bare sessions, so its median is
rough. The lean presets were built for long sonnet tasks (TESTS `[rule-model]`); a haiku result says less about them.

## Files

- `workshop/bench/claimGHM.py` (new, claims board; selftest 18 checks)
- `workshop/bench/x22GHM.py` (new, x22 table; selftest 6 checks)
- `workshop/bench/receiptsGHM.py` (new, standing, `--queue`, `--disagree`; selftest 7 checks)
- `workshop/vaults/wayfinder/first-whole-preset/25-the-frontier.md` (this ticket)
- `workshop/vaults/wayfinder/first-whole-preset/MAP.md` (decisions and frontier rewritten)
- `workshop/vaults/wayfinder/first-whole-preset/TESTS.md` (two lines: `[hybrids]`, `[heirs]`)

## Not verified

- Real parallel cloud sessions. The claims board was tested on one scratch clone and one scratch git repo. Two sessions
  pushing at once was not run.
- The gate. `config/checks.txt`: dupes_check and island_check exit 0 at the final head; `benchGHM.py --selftests` exits 0.
  `--map` was not run (the integrator's).
- The SessionStart line. It has not run inside a session.
- Windows. Everything was built and run on Linux.
- The `783ddb2e9482` headroom row (no row in usage.txt to check).
- The queue's cost. No run was made; the cost is the bare median times the sessions, from the rows.

## Next decider

Max or the integrator, in this order:
1. Add the SessionStart line above to `.claude/settings.json` (sessions cannot edit it).
2. Add the receipts column to the map generator (the three steps in section 4).
3. Choose the next paid round from section 5: the 43 haiku lines (33 pieces and 10 presets, about $46 upper bound) first,
   the 9 sonnet lines after.
   Each line is five sessions a side on its own sheet; a line becomes a receipt only with its own runs (rule: 5 against 5).

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: MAP.md Decisions so far: 24 decision lines (counted 2026-12-04: 11 bullets in MAP.md lines 41-55; the old 24 was wrong)
  Later reading: Change ticket line 18 to '9 decision lines in MAP.md Decisions so far', or name where the 24 count comes from (it is not a count of MAP.md lines).
- Claim: MAP.md Not yet specified: a table of 26 frontier rows
  Later reading: Change to: 'MAP.md Not yet specified: 8 bullet items; no frontier table was written.' Or write the table and cite its path.
- Claim: receiptsGHM counts: RECEIPT 1, COSTS 2, no receipt yet 33, never run 92, total 128
  Later reading: Add a date: 'as of 2026-11-28 (pre-port, 128 pieces): RECEIPT 1, COSTS 2, no receipt yet 33, never run 92. On 2026-11-30 the same command prints RECEIPT 1, COSTS 2, no receipt yet 74, never run 129 (206 pieces).'
- Claim: 12 disagreements with the hand list
  Later reading: Change to '11 disagreements as of 2026-11-30 (12 on 2026-11-28; lift.changed dropped out)'.
- Claim: proof queue: 52 lines, 270 sessions, $67.32; 10 presets and 42 pieces; headroom sheet d4e993eb9037 chosen
  Later reading: Date the totals: 'as of 2026-11-28: 52 lines, 270 sessions, $67.32, headroom d4e993eb9037 first. As of 2026-11-30: 60 lines, 295 sessions, $1.19; 5 preset and 55 piece lines; sheets-githubmaster 6dbc47775979 is now cheapest (47 lines).'
- Claim: wide-exam c8fc1f123a30 sonnet: bare 7 of 10 right, median $0.4671
  Later reading: Date the figure: 'as of 2026-11-28: bare 7 of 10 right, median $0.4671. As of 2026-11-30: bare 14 of 22 right, median $0.5348; lean-long 25 sonnet rows on this sheet.'
- Claim: receiptsGHM ... the universe: 128 installable pieces
  Later reading: Change to '128 installable pieces on 2026-11-28 (pre-port); 206 on 2026-11-30'.
- Claim: usage.txt has 0 of 3457 rows with label 783ddb2e9482
  Later reading: Change to '0 of 5192 rows (3457 rows on 2026-11-28)'.
- Claim: MAP.md was last changed 2026-11-25
  Later reading: Add a date: 'MAP.md was last changed 2026-11-25 (commit b585e854) before the 2026-11-28 master merge (1ac44e1f).'

