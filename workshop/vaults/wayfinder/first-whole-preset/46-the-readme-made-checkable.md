type: results ticket
status: written 2026-12-05 by the cloud session 012R3Cnd (worktree g-readme, branch g-readme); README reworded and extended, readmeGHM extended, panel placed; paid runs none ($0)
ticket: 46, the README made checkable (follows 38, the README against the rows, and 43, the goal line on sonnet)

# The README made checkable

## Goal anchor

Max's words, verbatim: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers
still right, proven 5 v 5."

## Counts, before and after

| | command | printed |
|---|---|---|
| before, the old tool | `python -B workshop/bench/readmeGHM.py` at commit e90939b7 | 8 claims: MATCH 2, DIFFERS 0, CANNOT 6 |
| before, the new tool on the old README | `git show HEAD:README.md > <scratch>/README.before.md; python -B workshop/bench/readmeGHM.py <scratch>/README.before.md` | 8 claims: MATCH 2, DIFFERS 0, CANNOT 6; right counts stated 3: OK 2, DIFFERS 0, CANNOT 1 |
| after | `python -B workshop/bench/readmeGHM.py` | 16 claims: MATCH 16, DIFFERS 0, CANNOT 0; right counts stated 11: OK 11, DIFFERS 0, CANNOT 0 |

No README number was changed. Words were added so the tool can find each figure's rows.

## Results table: the six CANNOT claims

| README line (now) | claim | why CANNOT before | rows that back it | words added | now |
|---|---|---|---|---|---|
| 184 | lean-skeleton -52%, haiku recall | no rows in usage.txt | `workshop/research/2026-11-25_stack-experiments/results.jsonl`, skeletonp v leanlong, haiku, 2026-11-28, 15 v 15 runs: -52% by median | the research folder's path | MATCH |
| 184 | lean-skeleton -56%, sonnet edit | no sheet named ("edit" names none) | the same file, rent-csv question (run.py's `rent` sheet), 4 v 4 runs: -56% | `(rent task)`, the path | MATCH |
| 185 | lean-bone -56%, haiku recall | no arm named | the same file, bonep v leanlong, 15 v 15: -56% | `against today's lean-long`, `(15 runs)`, the path | MATCH |
| 185 | lean-bone -62%, sonnet edit | no arm, no sheet | the same file, 4 v 4: -62% | `(rent task)`, `(4 runs)`, the path | MATCH |
| 189 | lean-long -29% vs bare, wide | no model; two sheet labels fit | usage.txt, wide-exam 9447a9c52134, sonnet, 2026-11-28 (ticket 24 round 1), 3 v 3: -28% by median (ticket 24's -29% is by mean); 3/3 right | `(wide-exam 9447a9c52134, sonnet, 3 runs each, ...; 2026-11-28)` | MATCH |
| 189 | lead-helpers -1% | no arm, no model | the same sheet, 3 v 3 against bare: +0% by median (ticket 24: -1% by mean), within 2 points | `against bare` | MATCH |

None had to be marked not re-checkable: every one has rows. The date on line 189 keeps out a fourth lean-long run on
that sheet (2026-11-30, worktree sq-fix) that pooled the claim to 4 v 3 runs.

## The ticket-43 result in README

Added under the situation table: one sentence that the goal line is not met, and a four-row table (lean-bone,
lean-skeleton, lean-long, lean-short against bare; long-cloud e421333d6a2b, sonnet, 5 runs each, 2026-12-04), each row
giving billed tokens and dollars by median run, and the right count. The tool checks all eight figures and four right
counts: all MATCH and OK.

| preset | billed tokens (median run) | dollars (median run) | right | receipt rule on tokens / dollars (from the tool) |
|---|---|---|---|---|
| lean-bone | -31% | -29% | 5/5 | met / met |
| lean-skeleton | -30% | -29% | 5/5 | met / met |
| lean-long | -20% | -17% | 5/5 | not met / met |
| lean-short | -19% | -29% | 4/5 | not met / met (one answer wrong) |

Ticket 43 states means (-30% tokens, -31% dollars for bone and skeleton; lean-long -23% dollars). README states
medians, as every other figure in its preset tables and as the tool computes. Medians are lower here because bare's
dearest run ($1.33, 4.19M tokens) pulls its mean up. Either way the best cut is about 30%: the goal line (over 50%) is
not met.

## What readmeGHM.py checks now

- A stated right count ("9/9 right", "5 of 5 right") against the rows: k/n against the preset's runs, else with this
  claim's other arm, else with every other arm the same README line names: the first set of exactly n runs. An arm
  with more runs than README's run count is counted by its same-sitting runs. OK, DIFFERS or CANNOT; DIFFERS turns a
  MATCH into DIFFERS. Line 183's "9/9 right" is 3 lean-short + 3 bare + 3 lean-long runs of the 19:45-20:41 sitting.
- A 12-hex sheet label in the words keeps the claim to that label.
- A clause that says "tokens" is checked on billed tokens (input + output + cache read + cache write, ticket 43's count).
- A cell naming `workshop/research/<folder>` reads that folder's rows; its run.py maps arms to presets and questions to
  sheets. A question id found in two sheets is read as no sheet (it was: the first sheet wins). None of the real
  folder's 6 ids is in both of its sheets, so the real figures do not move.

Selftest: `python -B workshop/bench/readmeGHM.py --selftest`, 36 checks, ALL OK (was 23, then 31 before the second
reader). Mutations, each in a
scratch copy outside the repo, each made the selftest exit 1: (1) a right count always OK; (2) a DIFFERS right count
no longer turns MATCH to DIFFERS; (3) the label filter dropped; (4) the token metric ignored; (5) the research source
ignored; (6) the every-arm set dropped; (7) same-sitting runs not used for counting (this one first survived: a case
was added, 6/6 from 3 preset runs and the 3 bare runs of its sitting out of 8, and it then exit 1). The second
reader then found 5 more holes; see below.

## Second reader

A skeptic planted 11 bugs in a scratch copy of commit 39ac85cd: 3 failed the selftest, 3 were equivalent (no hole),
5 passed it and were real holes. Each of the 5 was run again here, on a scratch copy of 39ac85cd: each passed the
selftest (`readme selftest: ALL OK`). Then each was fixed, and the same mutation run on the fixed tool:

| finding | reproduced | what was done | the mutation now |
|---|---|---|---|
| dropping cache write (or cache read) from billed tokens passes the selftest; on the real rows bare's median falls from 3,240,324 to 3,139,772 tokens and all 16 still MATCH | yes, both; the real-row median also seen | the p-tok fixture's fields are now out of proportion (500 v 1,000 tokens: 100+100+300+0 v 100+100+100+700), and a check pins the medians at 500 and 1,000 | dropping cache write, cache read or input: each exit 1 |
| right count `runs == n` changed to `runs >= n` passes | yes | a preset with 5 runs where README says "3/3 right": must be CANNOT | exit 1 |
| the every-arm set pooled arms from any line | yes | a preset on two lines (bare on one, lean-long on the other); "9/9 right" on the first must be CANNOT, not 9/9 from both lines | exit 1 |
| the same-sitting guard in counting (`mine["runs"] == c["runs"]`) untested | yes | a preset with 2 runs where README says 3, bare with 3 runs of its sitting and 2 wrong ones away; "5/5 right" must be CANNOT | exit 1 |
| a question id in two research sheets: first sheet wins, untested | yes | rule changed: such an id is read as no sheet (its rows cannot say which sheet ran); a fixture id in two sheets is checked to be no sheet's | ignoring the two-sheet rule: exit 1. Putting first-wins back under it changes nothing (the id is still no sheet's): equivalent |

The real README's audit is the same line for line before and after these fixes: 16 claims MATCH 16, right counts 11
OK 11. The report's earlier "7 of 7 mutations killed" stands for those 7; it did not cover these 5.

## The panel's five unplaced pieces

`python -B workshop/bench/panelGHM.py --selftest` went from `pieces placed: 215 of 220, unplaced: 5` to `220 of 220,
unplaced: 0`. Read from each piece's own docstring:

| piece | placed | why |
|---|---|---|
| acupuncturist.base | slot 1 (what shrinks the start) | one of its points is a start load that swelled, with the command that trims it (as budget.startgate caps it) |
| coroner.base | none | it tells a fresh session how the last one died and acts on a fresh start only, never after /clear (slot 6 is /clear); a report, not carried work |
| pharmacist.base | none | declared vs installed vs imported packages: a dependency fault, no slot speaks of it |
| somnologist.base | none | idle worktrees and gone branches: housekeeping, like sweep.pycache and sweep.hookfiles |
| guide.learn | none | the owner's /learn skill: it teaches the owner, longer on purpose, like guide.steps; it costs 0 at start |

## What is a result and what is a lead

Result (a tool with a selftest that can fail, on the real rows): every one of README's 16 preset-table figures and 11
right counts reproduces from its rows within 2 points. The four lines 184-185 figures meet the repo's run rule (15 v 15
and 4 v 4, 3 or more a side); only bone meets the receipt rule there.
Result, quoted from ticket 43 and reproduced by the tool: on one long task, 5 v 5, sonnet, lean-bone and lean-skeleton
cut billed tokens 30-31% by median with every answer right and every bare run dearer. The goal line is not met.
Lead: lead-helpers -1% and lean-long -29% on wide rest on 3 v 3 runs on one evening; the panel placements are
judgment from docstrings, not measurement.

## The weakest point

The research rows. Lines 184-185 are now checked against run.py's own arms (skeletonp, bonep, leanlong are "the shipped
preset, whole" by run.py's own words) on run.py's own copies, not against `ghm`-applied presets in usage.txt. The tool
trusts run.py's ARMS table to say which preset an arm is. And a sheet stem that is also a common word ("right", "all")
would be read as a task name: the selftest hit that once with its own made-up sheets.

## The next decider

Make readmeGHM a gate line: with 16 of 16 MATCH, a README figure that drifts from its rows would then stop a commit.
That is one line in `config/checks.txt`, which only Max edits; the tool would need an exit code (non-zero on any
DIFFERS or CANNOT), which it does not have yet. Then the 50% line: ticket 43's own next step (session length, ticket 36).

## Not verified

- That run.py's recall sheet is the same question set as usage.txt's recall-exam rows on the same day (two sources,
  two copies of the repo).
- The tool's figures in the README's other tables: only tables with a `Preset` column are read.
- Ticket 43's two wrong runs: not read.
- Whether acupuncturist's "start load that swelled" point fires on a real workspace: its docstring was read, it was not run.
- The full gate on another machine: run here only.
