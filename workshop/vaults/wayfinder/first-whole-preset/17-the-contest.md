type: experiment
status: open (built 2026-11-24; no entry has a bench row yet)

## Question

Which setup saves the most usage over long work? Max, 2026-11-24: "build literally 20 distinct unique, completely
uniquely arranged-fitted stacks (or presents, or maps or stackables) all designed as experiments in a contest to
see which stack setup actually saves the most tokens long term."

## The 20 entries

Each is a preset, `loadout/presets/race-<name>.json`, and answers one question. Every one was applied to a fresh
repo on 2026-11-24 (exit 0). The references they race against: `bare`, `lean-long`, `lean-deep`, `lean-lang`.

| Entry | The one question it answers | What is in it |
|---|---|---|
| `race-caps` | Do output caps alone save? | no piece; three output limits |
| `race-tools` | Does the tool cut alone carry the saving? | tools.lean |
| `race-trim` | Do the two output savers alone pay? | trim.pointer, cache.keep |
| `race-rtk` | Does rtk alone pay? | rtk.base |
| `race-prefix` | How much is saved before anyone types? | tools.lean, plugins.lean, skill listing 3%, auto memory off |
| `race-cards` | Do the cards alone pay? | graphify.base, fractal.base, fractal.rules |
| `race-map` | Does graphify's map at start beat cards on demand? | graphify.base+map, trim.pointer |
| `race-reads` | Do the three read savers pay on their own? | reads.once, reads.outline, reads.fence |
| `race-resume` | Is stopped-and-resumed work cheaper with a code-written packet? | packet.state, compact.base, cache.keep |
| `race-helper` | Does a lead that hands reading to haiku helpers pay? | graphify.base, fractal.base, fractal.herdr, subagents.base |
| `race-haiku` | Do haiku subagents pay with no helper tool and no cards? | subagents.base |
| `race-short` | lean-long with a 5-minute prompt cache | lean-long's pieces |
| `race-early` | lean-long compacting at 70% | lean-long's pieces |
| `race-wide` | lean-long with a 300,000 compaction window | lean-long's pieces |
| `race-sutra` | Does sutra for Claude's own notes pay? | tools.lean, trim.pointer, skills.lang (sutra) |
| `race-longrun` | Do longrun and ops-lean pay on long work? | packet.state, skills.lang (longrun, ops-lean) |
| `race-indra` | Does layered memory pay? | memory.base, skills.lang (indra) |
| `race-recipes` | Does a solved task's recipe save turns? | tools.lean, trim.pointer, memory.recipes |
| `race-denytools` | deny.tools against tools.lean | deny.base, deny.tools, trim.pointer, cache.keep |
| `race-all` | Does everything at once still save? | lean-deep's pieces, fractal.herdr, four languages |

## Entries added after the first twenty (none run yet)

- Eight hybrids, `cross-*.json`, each crossed from named parents before round 1 was read (Max: "create 4-18 new
  contest participant-hybrids ... Do not start the contest just make the hybrids"): cross-tools-trim,
  cross-prefix-rtk, cross-cards-helper, cross-long-plain, cross-long-helper, cross-short-wide, cross-resume-notes,
  cross-small-proven. Three carry a parent that lost round 1 (race-rtk or race-helper).
- Six of a third set, `heir-*.json`, built after round 1 was read, each following a named lead: heir-all-short,
  heir-all-early, heir-all-trimmed (race-all without rtk and the read savers), heir-start-small, heir-sutra-recipes,
  heir-long-dry (lean-long without rtk).
Each preset's `for` says what it tests. The whole field, 38 with the references, is one table in the `perm
handoffs` note `2026-11-24_0845_012R3Cnc_contestants-brief-and-open.md`.

## The rules of the contest

1. Same task, same model, same machine for every entry in a round. Rows from another machine are another round.
2. A round is at least three runs an entry. One run is a lead: the same arm has cost 2.0 and 2.6 times apart.
3. A wrong answer loses, whatever it cost.
4. The score is the billed total (`cost_list_usd`), then turns. `benchGHM.py --rent` gives the verdict against bare.
5. "Long term" needs long tasks: `long-task/long-exam.toml` and `resume-exam.toml` (they need C:/Autotrade.3), and
   `read-task/wide-exam.toml` (runs anywhere, on GithubMaster itself). On sonnet-5-5 no session calls Read, so
   `race-reads` can only be judged on opus.
6. An entry that does not beat `bare` in two rounds is deleted. The winner's lever goes into lean-long.

## One round

    python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml --model sonnet --arm bare --arm lean-long --arm race-caps --arm race-tools ...

About $0.40 and 2 to 5 minutes a run on sonnet (one bare run, 2026-11-24, cloud). 22 arms, three runs: about $26.

## The workflows an entry is mapped on

| Workflow | Sheet | What it stresses | Where it runs |
|---|---|---|---|
| Build, wide | `read-task/wide-exam.toml` | many files, edits, the repo's tests | anywhere (GithubMaster itself) |
| Stop and resume | `read-task/wide-resume-exam.toml` | a handoff, re-orienting after /clear | anywhere |
| Find and answer | `recall-exam.toml` | locating, no edits | anywhere |
| Build, long; resume, long | `long-task/long-exam.toml`, `resume-exam.toml` | compaction, a real project's laws | the PC only (C:/Autotrade.3) |

## Effects: what a row measures, and what no row measures

Measured in every usage row (so the map can show them an entry and a workflow at a time): right or wrong by a
hidden grade; billed total; tokens of each kind (cache written, cache read, output, input); turns; seconds; calls
of each tool (so: does it read with Read or with the shell, does it edit with Edit or with scripts, does it start
subagents); files read more than once; refusals; compactions; hook time before the first request.

Not measured by any row; say so wherever a result is quoted:
- how good the work is beyond passing the grade (reuse of what the file had, readability, slop);
- what Max has to read: length and plainness of the replies;
- what a setup costs or saves over days: memory that carries between sessions, a recipe offered a week later;
- start cost in a real interactive session with Max's user settings and plugins (the bench strips them);
- the cost a helper started by a shell command adds (it is outside the lead's row: the 2026-11-24 helper test
  measured it apart, about $0.022 beside a $0.060 lead);
- plan usage (the weekly share), as against list dollars.

## Rounds log (newest last; each table is medians an entry, counted by a throwaway script from `workshop/bench/usage.txt`, cloud rows only)

### 2026-11-24, before round 1: the opus runs of the wide task (batch still running when written)

| workflow | model | entry | runs | right | $ median (range) | cache written | cache read | out | turns | seconds | Bash | Read | Edit | subagents | re-reads | refusals | compactions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wide-four | opus | `lean-deep~reads.fence` | 1 | 1/1 | 1.29 (1.29-1.29) | 73,312 | 1,233,895 | 21,188 | 41 | 312 | 23 | 9 | 6 | 0 | 6 | 1 | 1 |
| wide-four | opus | `lean-deep~reads.outline` | 1 | 1/1 | 1.30 (1.30-1.30) | 74,316 | 1,278,254 | 21,574 | 43 | 281 | 25 | 11 | 5 | 0 | 8 | 0 | 1 |
| wide-four | opus | `lean-deep~reads.once` | 2 | 2/2 | 1.30 (1.29-1.31) | 75,700 | 1,317,024 | 20,512 | 45 | 299 | 21 | 12 | 8 | 0 | 6 | 1 | 1 |
| wide-four | opus | `lean-deep` | 3 | 3/3 | 1.54 (1.34-1.73) | 94,655 | 1,392,176 | 24,271 | 43 | 281 | 24 | 11 | 0 | 0 | 7 | 1 | 1 |
| wide-four | opus | `bare` | 3 | 3/3 | 1.74 (1.69-1.98) | 94,780 | 1,952,626 | 28,582 | 41 | 370 | 31 | 11 | 0 | 0 | 6 | 0 | 2 |
| wide-four | sonnet | `bare` | 1 | 1/1 | 0.43 (0.43-0.43) | 50,920 | 997,055 | 11,573 | 22 | 122 | 20 | 0 | 0 | 0 | 0 | 0 | 1 |

### 2026-11-24, the opus batch finished: three runs an arm, all right

| workflow | model | entry | runs | right | $ median (range) | cache written | cache read | out | turns | seconds | Bash | Read | Edit | subagents | re-reads | refusals | compactions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wide-four | opus | `lean-deep~reads.fence` | 3 | 3/3 | 1.20 (1.18-1.29) | 70,797 | 1,221,958 | 20,438 | 38 | 312 | 23 | 9 | 3 | 0 | 6 | 1 | 1 |
| wide-four | opus | `lean-deep~reads.once` | 3 | 3/3 | 1.29 (1.29-1.31) | 75,042 | 1,386,796 | 20,522 | 40 | 328 | 25 | 10 | 2 | 0 | 6 | 1 | 1 |
| wide-four | opus | `lean-deep~reads.outline` | 3 | 3/3 | 1.32 (1.30-1.35) | 75,935 | 1,278,254 | 21,574 | 47 | 284 | 25 | 11 | 8 | 0 | 8 | 1 | 1 |
| wide-four | opus | `lean-deep` | 3 | 3/3 | 1.54 (1.34-1.73) | 94,655 | 1,392,176 | 24,271 | 43 | 281 | 24 | 11 | 0 | 0 | 7 | 1 | 1 |
| wide-four | opus | `bare` | 3 | 3/3 | 1.74 (1.69-1.98) | 94,780 | 1,952,626 | 28,582 | 41 | 370 | 31 | 11 | 0 | 0 | 6 | 0 | 2 |

`benchGHM.py --rent`, the same rows: reads.fence COSTS (its absence $0.310 cheaper, 1.18-1.29 against 1.34-1.73);
reads.once COSTS ($0.243 cheaper, 1.29-1.31); reads.outline no receipt yet ($0.218 cheaper, 1.30-1.35, the ranges
touch at 1.34); lean-deep whole against bare no receipt yet (1.34-1.73 against 1.69-1.98).

Read with care: taking out any one of the three gave nearly the same saving, and lean-deep's own three runs spread
the widest (1.34-1.73). That fits three unlucky lean-deep runs as well as it fits three savers that each cost. What
it does not fit is any read saver paying on this task. How often each saver acted was not counted reliably (the
preset's own steps name the savers, so a text search of a transcript cannot tell a saver's reply from its mention).

### 2026-11-24, round 1 stopped after two runs and begun again: the task had become ambiguous

The first bare run of round 1 was graded WRONG. Cause, read from its transcript: the contest's own preset
`race-map` names the piece `graphify.base+map`, and the ask ("a piece written with options after its name still
counts by its name") did not say whether that counts as `graphify.base`. The session said yes; the grade says no.
The ask now says a name with a `+` is a piece of its own. That changes the sheet's label, so the rows of the old
wording (label `b3d04fd9397b`: every opus row above, and two sonnet rows of 07:11 and 07:13) are a closed set and
are never pooled with round 1. Lesson for every later round: adding a preset changes the repo the task runs on;
check the grade still has one right answer before spending.

### 2026-11-24, round 1: 22 arms, wide task, sonnet, cloud, one run each (sheet label `a0e042b033ff`)

All 22 right. One run an arm: every line below is a lead, not a result.

| entry | right | $ | against bare | cache written | cache read | out | turns | seconds | Bash | other tools | refusals | compactions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `race-all` | yes | 0.275 | -42% | 33,681 | 529,827 | 8,772 | 17 | 91 | 16 | none | 0 | 0 |
| `race-early` | yes | 0.287 | -40% | 33,643 | 615,588 | 9,069 | 21 | 94 | 19 | Write 1 | 2 | 0 |
| `race-short` | yes | 0.288 | -40% | 42,203 | 808,585 | 10,118 | 23 | 102 | 20 | Read 2 | 1 | 0 |
| `race-sutra` | yes | 0.312 | -35% | 38,217 | 670,025 | 9,188 | 20 | 88 | 19 | none | 0 | 0 |
| `race-recipes` | yes | 0.328 | -31% | 38,659 | 761,074 | 9,715 | 22 | 106 | 21 | none | 0 | 0 |
| `lean-long` | yes | 0.337 | -29% | 40,119 | 738,455 | 10,261 | 22 | 101 | 21 | none | 2 | 0 |
| `race-prefix` | yes | 0.350 | -27% | 43,545 | 765,347 | 9,892 | 20 | 114 | 19 | none | 0 | 0 |
| `race-denytools` | yes | 0.356 | -25% | 48,654 | 728,369 | 8,831 | 22 | 103 | 21 | none | 2 | 0 |
| `race-tools` | yes | 0.370 | -22% | 46,578 | 750,884 | 10,873 | 19 | 101 | 18 | none | 0 | 0 |
| `race-wide` | yes | 0.406 | -15% | 45,145 | 1,028,810 | 12,196 | 27 | 156 | 24 | Read 2 | 1 | 0 |
| `race-trim` | yes | 0.413 | -13% | 45,336 | 1,098,227 | 11,842 | 22 | 118 | 19 | Read 1 | 0 | 1 |
| `race-caps` | yes | 0.418 | -12% | 47,510 | 895,903 | 13,540 | 18 | 118 | 16 | none | 0 | 1 |
| `race-reads` | yes | 0.436 | -9% | 49,436 | 909,466 | 13,802 | 19 | 125 | 17 | none | 0 | 1 |
| `race-cards` | yes | 0.438 | -8% | 51,833 | 927,446 | 13,236 | 19 | 120 | 17 | none | 0 | 1 |
| `race-map` | yes | 0.446 | -6% | 50,571 | 1,077,273 | 13,278 | 23 | 129 | 21 | none | 0 | 1 |
| `race-haiku` | yes | 0.466 | -2% | 50,655 | 1,131,988 | 14,675 | 23 | 129 | 21 | none | 0 | 1 |
| `bare` | yes | 0.477 | +0% | 52,050 | 998,611 | 15,759 | 21 | 125 | 18 | bash 1 | 0 | 1 |
| `race-indra` | yes | 0.485 | +2% | 56,259 | 1,041,305 | 14,624 | 23 | 140 | 21 | none | 0 | 1 |
| `race-longrun` | yes | 0.493 | +3% | 52,636 | 1,228,254 | 15,174 | 25 | 152 | 22 | bash 1 | 0 | 1 |
| `race-resume` | yes | 0.494 | +4% | 55,841 | 940,726 | 16,258 | 22 | 153 | 20 | none | 0 | 1 |
| `race-helper` | yes | 0.536 | +13% | 59,797 | 1,200,938 | 16,769 | 25 | 155 | 22 | bash 1 | 0 | 1 |
| `race-rtk` | yes | 0.575 | +21% | 60,126 | 1,454,828 | 18,320 | 30 | 201 | 27 | Read 1 | 0 | 1 |

What it shows:
- Every entry that cost under $0.41 cuts the tool list (tools.lean or deny.tools), and none of those compacted;
  every entry without a tool cut compacted once, bare included. The session env sets a 100,000 compaction
  window, so a smaller start kept these runs under it. That is one mechanism seen 10 times in 10 (the ten cheapest entries), in one round.
- The cheapest four: race-all (-42% against bare), race-early (-40%), race-short (-40%), race-sutra (-35%).
  lean-long is sixth (-29%). race-all holds the most pieces and was cheapest: more did not cost more here.
- Costlier than bare: race-rtk (+21%, 30 turns), race-helper (+13%; it started no helper: 0 subagents and no
  helper line in its tools), race-resume, race-longrun, race-indra (+2 to +4%: inside what one run can vary).
- Single levers that did little alone: race-haiku (-2%), race-map (-6%), race-cards (-8%), race-reads (-9%;
  sonnet does not call Read, so the read savers had nothing to act on).
- Not shown by this round: anything about long work. The task is two minutes and compacts at most once.

The contest is paused here on Max's word (2026-11-24: "now we take a pause"). Round 2 is not started.

### 2026-11-24, the contest so far declared not valid: the answer key lay in every copy

Max asked "is the contest valid?" Checked from the kept transcripts: the hidden test files sat in the repo's own
vault, so every session's copy held them, beside the pages that describe the task. Of the 25 contest runs (new
wording), the name of a hidden test appeared in 14 transcripts and 3 sessions opened or ran the test (race-early,
race-haiku, race-resume). Of the 18 opus and pilot runs (old wording), 14 saw the name and 4 opened it (one bare,
three leave-out arms). A session that reads the grade works differently and cannot fail, so neither the costs
nor "all right" can be trusted from those rows. Round 2 was stopped after 3 runs.

Also found, smaller: every arm's first request reads a start cached by an earlier run (about 31,000 tokens with
the full tool list, about 13,000 with the tool cut), so the order of arms did not favour the leaders; but
race-denytools, whose tool list is its own, paid a cold start (0 read, 18,587 written), which overstates it by
about $0.10 against the others.

Fixed in the bench (`exam`): a copy never holds the sheet's own folder, nor what the sheet names under `hide`
(here the wayfinder and perm handoffs vaults, and scratch/). Proven: a clean copy holds no hidden test and no
file that names `rent_csv`; the grade fails on it as committed and passes with the reference solution. The sheets'
text changed, so their label did too: rows with labels `b3d04fd9397b` and `a0e042b033ff` are closed sets, kept
as they are and never pooled with what follows. Everything those rows suggested is a lead to be run again.

### 2026-11-24, the clean contest: 82 runs, 36 arms, sonnet, the wide task, cloud (sheet label `c8fc1f123a30`)

Copies without the answer key. Every transcript was searched for the hidden test's name: none of the 82 holds
it. 81 right; the one wrong run is `heir-all-short`'s fourth.

| entry | runs | right | $ median | $ range | against bare | compactions |
|---|---|---|---|---|---|---|
| `heir-all-short` | 5 | 4/5 | 0.259 | 0.250-0.276 | -42% | 0 in 5 |
| `race-short` | 5 | 5/5 | 0.267 | 0.235-0.289 | -40% | 0 in 5 |
| `race-early` | 5 | 5/5 | 0.270 | 0.249-0.314 | -40% | 0 in 5 |
| `heir-all-trimmed` | 5 | 5/5 | 0.283 | 0.243-0.322 | -37% | 0 in 5 |
| `lean-long` | 5 | 5/5 | 0.299 | 0.275-0.322 | -33% | 0 in 5 |
| `cross-short-wide` | 3 | 3/3 | 0.302 | 0.203-0.323 | -32% | 0 in 3 |
| `race-all` | 5 | 5/5 | 0.307 | 0.274-0.350 | -31% | 0 in 5 |
| `heir-all-early` | 3 | 3/3 | 0.314 | 0.296-0.327 | -30% | 0 in 3 |
| `heir-start-small` | 5 | 5/5 | 0.321 | 0.276-0.355 | -28% | 0 in 5 |
| `cross-small-proven` | 3 | 3/3 | 0.324 | 0.313-0.329 | -27% | 0 in 3 |
| `heir-long-dry` | 3 | 3/3 | 0.329 | 0.323-0.357 | -26% | 0 in 3 |
| `cross-resume-notes` | 1 | 1/1 | 0.338 | 0.338-0.338 | -24% | 0 in 1 |
| `race-sutra` | 3 | 3/3 | 0.341 | 0.300-0.452 | -24% | 0 in 3 |
| `cross-cards-helper` | 1 | 1/1 | 0.348 | 0.348-0.348 | -22% | 0 in 1 |
| `race-tools` | 1 | 1/1 | 0.349 | 0.349-0.349 | -22% | 0 in 1 |
| `cross-tools-trim` | 1 | 1/1 | 0.349 | 0.349-0.349 | -22% | 0 in 1 |
| `race-recipes` | 3 | 3/3 | 0.370 | 0.307-0.373 | -17% | 0 in 3 |
| `race-prefix` | 3 | 3/3 | 0.372 | 0.367-0.414 | -17% | 0 in 3 |
| `race-wide` | 1 | 1/1 | 0.372 | 0.372-0.372 | -17% | 0 in 1 |
| `race-denytools` | 1 | 1/1 | 0.395 | 0.395-0.395 | -12% | 0 in 1 |
| `cross-long-plain` | 1 | 1/1 | 0.411 | 0.411-0.411 | -8% | 0 in 1 |
| `cross-long-helper` | 1 | 1/1 | 0.416 | 0.416-0.416 | -7% | 0 in 1 |
| `heir-sutra-recipes` | 1 | 1/1 | 0.429 | 0.429-0.429 | -4% | 0 in 1 |
| `race-haiku` | 1 | 1/1 | 0.437 | 0.437-0.437 | -2% | 1 in 1 |
| `race-longrun` | 1 | 1/1 | 0.440 | 0.440-0.440 | -2% | 1 in 1 |
| `race-cards` | 1 | 1/1 | 0.447 | 0.447-0.447 | -0% | 1 in 1 |
| `bare` | 5 | 5/5 | 0.447 | 0.417-0.474 | +0% | 5 in 5 |
| `race-resume` | 1 | 1/1 | 0.451 | 0.451-0.451 | +1% | 1 in 1 |
| `race-caps` | 1 | 1/1 | 0.459 | 0.459-0.459 | +3% | 1 in 1 |
| `race-trim` | 1 | 1/1 | 0.469 | 0.469-0.469 | +5% | 1 in 1 |
| `race-reads` | 1 | 1/1 | 0.476 | 0.476-0.476 | +7% | 1 in 1 |
| `cross-prefix-rtk` | 1 | 1/1 | 0.485 | 0.485-0.485 | +9% | 0 in 1 |
| `race-indra` | 1 | 1/1 | 0.506 | 0.506-0.506 | +13% | 1 in 1 |
| `race-helper` | 1 | 1/1 | 0.534 | 0.534-0.534 | +20% | 1 in 1 |
| `race-map` | 1 | 1/1 | 0.744 | 0.744-0.744 | +67% | 2 in 1 |
| `race-rtk` | 1 | 1/1 | 0.764 | 0.764-0.764 | +71% | 2 in 1 |

`benchGHM.py --rent` on these rows gives RECEIPT against bare (every run under every bare run) to thirteen
entries, among them all with five runs: race-short, race-early, heir-all-trimmed, lean-long, race-all,
heir-start-small, and heir-all-short (which has a wrong run). race-sutra: no receipt yet (one run at $0.452).

**The call.** Rule 3 puts `heir-all-short` out: one wrong answer in five, the only one in 82 clean runs; its
cause is not known (the copy is gone). Of the entries right every time, **`race-short` has the lowest median
($0.267, 40% under bare)**. It is lean-long with a 5-minute prompt cache. Against lean-long ($0.299) it wins 22
or 23 of the 25 pairings of runs and the two ranges touch between $0.275 and $0.289, so by the strict rule
(ranges apart) race-short, race-early, heir-all-trimmed, lean-long and race-all are one group. Two things
separate them anyway. race-early is lean-long plus compacting at 70%, and no run of it compacted: on this task
it is lean-long, and their difference is noise. race-short's edge has a known cause in the price list (a
5-minute cache write is 1.25x input, a 1-hour write 2x) and the PC rows of 2026-11-23 point the same way.

So: the winning set of pieces is lean-long's. With nobody pausing (a bench, scheduled work, a long job) the
5-minute cache is the cheaper setting: `race-short`. With a person in the session, pauses over five minutes
rebuild the whole cache (ticket 15: 1.261x on Max's own 400 transcripts), so there it is `lean-long` as it is.

Why the leaders win, read from the rows: bare compacted in 5 of 5 runs; no run of any entry under $0.36 compacted
at all. `heir-start-small`, two pieces and a few limits, is 28% under bare by itself; the rest of lean-long adds
about five to twelve points. The levers over all 82 runs (ridge least squares of a run's cost on which levers its
preset holds; a 90% range from 400 resamples; levers that always travel together share their credit, so read
pairs, not single rows):

| lever | runs with it | effect on a run's cost $ | 90% range (bootstrap) | reading |
|---|---|---|---|---|
| limit:tool search, no git text | 66 | -0.069 | -0.088 to -0.042 | saves |
| setting:5-minute cache | 13 | -0.062 | -0.078 to -0.032 | saves |
| tools.lean | 65 | -0.054 | -0.078 to -0.033 | saves |
| fractal.rules | 43 | -0.044 | -0.067 to -0.004 | saves |
| limit:output caps | 54 | -0.042 | -0.068 to -0.022 | saves |
| limit:compact at 70% | 8 | -0.028 | -0.047 to -0.002 | saves |

Every other lever's range crosses zero. On this task `fractal.herdr` read as a cost in the fit at 49 runs and
no run started a helper; `race-rtk` ($0.764) and `race-map` ($0.744) were the dearest single runs.

Not shown: anything about long work or about quality. The task is two minutes, bare passes it 5 of 5, and one
machine ran everything. On long work only lean-long has rows (PC, five runs an arm).

What the earlier rows showed (leads; the leave-out arms had one or two runs then):
- The model changes the workflow more than any piece: sonnet-5-5 never calls Read or Edit (shell reads, scripted
  edits, half the turns); opus calls Read about 11 times a run with 6 to 8 re-reads.
- lean-deep reads about 0.56 million fewer cached tokens than bare on opus (1.39 against 1.95 million) and takes
  one compaction where bare takes two; its dollar range (1.34-1.73) still touches bare's (1.69-1.98): no receipt.
- No run without a read saver has cost more than the cheapest lean-deep run. So far the read savers show no
  receipt on this task.

### 2026-11-27, the result put to use

| change | where | why |
|---|---|---|
| new preset `lean-short`: lean-long as it is now, with a 5-minute prompt cache | `loadout/presets/use/lean-short.json` | the winner's setting, for work nobody pauses (the bench, scheduled tasks, a long job left to run) |
| `presetGHM.py --selftest` fails when lean-short and lean-long differ in more than the cache | `loadout/presets/presetGHM.py` | race-short had already drifted from lean-long (lean-long gained limits and settings after the race); proven: a changed limit in lean-short makes it fail |
| the cache note names this result and lean-short | `lean-long.json`, `lean-talk.json` | a person in the session keeps the 1-hour cache, as the call says |
| `race-short` marked winner, `heir-all-short` marked out | their `for` lines | both kept as the record of what was raced |
| deleted by rule 6 (not under bare in round 1 nor in the clean contest) | `race-indra`, `race-resume`, `race-helper`, `race-rtk` | their bench rows stay in `workshop/bench/usage.txt` |

Checked: `presetGHM.py --selftest` PRESETS OK (90 presets); `apply lean-short <fresh clone> --local` exit 0, the clone's
settings hold `promptCacheTtl` 5m, git sees the same three files changed as a lean-long apply.

Not changed: the cloud start stays lean-talk (lean-long's pieces, 1-hour cache), because a person is in those sessions.
The setup script cannot tell a scheduled session from one a person is in; a scheduled task that should run lean-short
applies it itself (`python3 -B loadout/presets/presetGHM.py apply lean-short . --local`). Not measured: lean-short as
it is now (it holds lean-long's later limits, which race-short did not); long work; quality.
