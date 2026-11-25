# Handoff: the contest's 38 contestants, the stackable brief, what is open (2026-11-24, session 012R3Cnc, second note)

Written in the vault on Max's word ("I need the /handoff to contain all the contestants we have right now").
It follows the note `2026-11-24_0611_012R3Cnc_cloud-wide-task-languages-contest.md` of the same session, which
still holds what a cloud session can and cannot use. This one holds the contest and what came after.

## Start here

1. Branch `claude/wizardly-gates-l99u1d`, draft pull request 7 on `max0wellseltzer-wow/GithubMaster`; and branch
   of the same name, draft pull request 5, on `max0wellseltzer-wow/brain`. Neither is merged.
2. Read, in this order, all in `workshop/vaults/wayfinder/first-whole-preset/`:
   `TESTS.md` (the test memory, indra form: what is known now in 14 lines), `17-the-contest.md` (rules, every
   round's table and reading), `18-the-stackable-brief.md` (the assignment for the session that writes the next
   stackables).
3. The contest is paused by Max ("do not worry about the contest yet"). Do not start a round unasked.

## Read this first: the rounds below are not valid as results

After this note was written Max asked "is the contest valid?" It was not: the hidden test lay in every copy the
bench made, and 7 of 43 sessions had opened it. The bench is fixed (a copy leaves out the sheet's folder and what
the sheet lists under `hide`), every earlier wide-task row is a lead only, and the contest was started again on
clean copies (all 36 arms once, then two more runs for the leaders). The "Round 1" column in the table below is
from the void round. `TESTS.md` and ticket 17 hold the current state. Another session (012R3Cndw8) is re-running
the read-saver arms on the fixed bench and will open a pull request against this branch.

## Every contestant (38: 4 references, 20 of the first set, 8 hybrids, 6 of the third set)

All are presets in `loadout/presets/`. Every one was applied to a fresh repo (exit 0). Round 1 is one run each,
sonnet, the wide task, in the cloud: leads, not results. "not run" means no row exists.

| Contestant | Set | Pieces | Round 1 (sonnet, wide task, 1 run) | What it tests |
|---|---|---|---|---|
| `bare` | reference | 0 | right, $0.477 | no preset at all |
| `lean-long` | reference | 12 | right, $0.337 (-29% against bare) | Long, context-heavy work where time is cheap and usage is not (Max, 2026-11-23: "longer and cheaper", the one  |
| `lean-deep` | reference | 14 | not run | lean-long plus the read and memory savers under test (2026-11-23): big whole reads answered with an outline, g |
| `lean-lang` | reference | 13 | not run | lean-long plus Max's saving languages as skills of the repo (Max, 2026-11-24: "I need all my best token saving |
| `race-all` | first (race) | 18 | right, $0.275 (-42% against bare) | Everything at once: lean-deep's pieces, the helper tool, the four saving languages. Does more still save, or does the load cost more than it buys? |
| `race-caps` | first (race) | 0 | right, $0.418 (-12% against bare) | Do output caps alone save, with no piece installed? |
| `race-cards` | first (race) | 3 | right, $0.438 (-8% against bare) | Do the cards alone pay: locating by card instead of grep and whole reads? |
| `race-denytools` | first (race) | 4 | right, $0.356 (-25% against bare) | deny.tools against tools.lean: the other tool cut, with the same savers beside it. |
| `race-early` | first (race) | 12 | right, $0.287 (-40% against bare) | lean-long compacting at 70%: the lever lean-long left out because each compaction rebuilds the cache. |
| `race-haiku` | first (race) | 1 | right, $0.466 (-2% against bare) | Do haiku subagents for wide reading pay with no helper tool and no cards? |
| `race-helper` | first (race) | 4 | right, $0.536 (+13% against bare) | Does a lead that hands its reading to haiku helpers and reads one card back pay? |
| `race-indra` | first (race) | 2 | right, $0.485 (+2% against bare) | Does layered memory pay: memory notes kept, written as indra layers? |
| `race-longrun` | first (race) | 2 | right, $0.493 (+3% against bare) | Do longrun and ops-lean pay on long work: what to load, when to start fresh, a handbrief of 600 tokens? |
| `race-map` | first (race) | 2 | right, $0.446 (-6% against bare) | Does graphify's map at start beat cards on demand? |
| `race-prefix` | first (race) | 2 | right, $0.350 (-27% against bare) | How much is saved before anyone types: tools cut, plugins cut, skill listing held to 3%? |
| `race-reads` | first (race) | 3 | right, $0.436 (-9% against bare) | Do the three read savers pay on their own, where a model reads with Read? |
| `race-recipes` | first (race) | 3 | right, $0.328 (-31% against bare) | Does a solved task's recipe, offered on a like task, save turns? |
| `race-resume` | first (race) | 3 | right, $0.494 (+4% against bare) | Does work that stops and resumes get cheaper by a packet written by code and a told compaction? |
| `race-rtk` | first (race) | 1 | right, $0.575 (+21% against bare) | Does rtk alone pay: every shell command's output shortened by a program? |
| `race-short` | first (race) | 12 | right, $0.288 (-40% against bare) | lean-long with a 5-minute prompt cache: cheaper when nobody pauses (measured so, headless, 3 runs)? |
| `race-sutra` | first (race) | 3 | right, $0.312 (-35% against bare) | Does sutra for what Claude writes for Claude pay on top of the tool cut and trim? |
| `race-tools` | first (race) | 1 | right, $0.370 (-22% against bare) | Does cutting unused tools alone carry the saving (lean-long without it lost most of its)? |
| `race-trim` | first (race) | 2 | right, $0.413 (-13% against bare) | Do the two output savers alone pay: long output cut to a pointer, a warm cache kept? |
| `race-wide` | first (race) | 12 | right, $0.406 (-15% against bare) | lean-long with a 300,000 compaction window: one live run compacted at 271,080 and cost 12.9% less. |
| `cross-cards-helper` | hybrids (cross) | 6 | not run | find by card, hand wide reading to a haiku helper, with the tool cut under both |
| `cross-long-helper` | hybrids (cross) | 13 | not run | lean-long with the helper tool: the lead keeps its cards and stops reading widely itself |
| `cross-long-plain` | hybrids (cross) | 9 | not run | lean-long without the graph and the cards: do the cards earn the load they add? |
| `cross-prefix-rtk` | hybrids (cross) | 3 | not run | everything that shrinks the start, plus the program that shortens every command's output |
| `cross-resume-notes` | hybrids (cross) | 5 | not run | work that stops and resumes: a packet written by code, a told compaction, and Claude's own notes written short |
| `cross-short-wide` | hybrids (cross) | 12 | not run | lean-long for runs nobody pauses: a 5-minute cache and a 300,000 compaction window, so fewer compactions and cheaper writes |
| `cross-small-proven` | hybrids (cross) | 4 | not run | only what a row has shown to pay: the tool cut, the packet, trim, haiku readers |
| `cross-tools-trim` | hybrids (cross) | 3 | not run | the three cheapest single levers together, no graph and no cards |
| `heir-all-early` | third (heir) | 18 | not run | race-all and race-early (-40%): everything, compacting at 70% |
| `heir-all-short` | third (heir) | 18 | not run | race-all (cheapest, -42%) and race-short (-40%): everything, with a 5-minute cache for runs nobody pauses |
| `heir-all-trimmed` | third (heir) | 14 | not run | race-all without the four pieces that cost more than they bought (rtk.base +21% alone in round 1; the read savers on opus) |
| `heir-long-dry` | third (heir) | 11 | not run | lean-long (-29%) without rtk.base: does lean-long carry a piece that costs? |
| `heir-start-small` | third (heir) | 2 | not run | the round's clearest pattern: the ten cheapest entries cut the tool list and none compacted. Only what makes the start small |
| `heir-sutra-recipes` | third (heir) | 4 | not run | race-sutra (-35%) and race-recipes (-31%): the two cheap notation and memory levers on the tool cut |

Round 1's clearest pattern: the ten cheapest entries all cut the tool list and none compacted; the other twelve
compacted once. Three hybrids carry a parent that lost round 1 (`race-rtk`, `race-helper`): `cross-prefix-rtk`,
`cross-cards-helper`, `cross-long-helper`. `race-helper` started no helper, so the helper idea was not tested
by it. The next round as last planned: the ten entries under $0.41 and bare, two more runs each (about $8);
then the hybrids and the third set, three runs each. A winner needs every run of it under every run of bare,
and its range apart from the runner-up's, or it is a tie.

When there is a winner (Max, 2026-11-24): save it, name it the standard cloud preset, and make cloud sessions
start with it. The way found for that: one line in the cloud environment's setup script that applies the preset
to the fresh clone (Max approves the line on a card). Test first what the apply changes in a clone of
GithubMaster itself, and do not run the bench from a session that has the preset applied (its limits reach
every arm, bare included).

## What else this session left

| What | Where | State |
|---|---|---|
| The opus batch on the read savers | ticket 17; `TESTS.md` [reads] | reads.fence COSTS, reads.once COSTS, reads.outline no receipt; lean-deep against bare no receipt |
| The stackable brief | ticket 18 | Max answered its eight questions; holds 12 findings with their places, 38 checked sources, 10 systems, 21 bred designs with prior art (all "partly exists"), 13 more from far parents with theirs (12 partly, 1 exists), the families, the proof |
| The test memory | `TESTS.md` | saved on Max's yes; update a line in place after every round |
| Max's cowork work | the brain repo, `brain/library/cowork-2026-11-24/` (655 files, a catalog) | in pull request 5 there |
| The librarian in the cloud | the brain repo, `skill-library/librarian/SKILL.md` | works where the brain repo is cloned; Max was sent `librarian.zip` to add to his account's skills |
| Hybrids worktree | `.claude/worktrees/hybrids` | merged; nothing left only there |

## Open, and whose

- Max: merge the two pull requests; upload `librarian.zip` as an account skill; add the brain repo to the cloud
  environment's repositories; is `lift` the name of the quality-raising family; when the contest resumes.
- Next session: add to ticket 18 the rows of the second source search (toward 77 sources), which was still
  running when this session ended, if they are not there. The prior art for the 13 far-parent designs is in.
- Next session: before any piece is tested for quality, write tasks bare fails some of the time; on the wide
  task every arm is right, so neither a lift nor a loss can show.
- Not looked into: why `cache.keep` read as not-idempotent in the cloud's `--stacks` run; the bench exits 0
  when a preset's piece refuses.

## Max's words since the first note, verbatim

- "make sure you find a winner to the contest at some point."
- "and when you FINALLY HAVE a contest winner SAVE the stack or preset and then immediately after that implement
  it as the standard starting preset for any claude cloud githubmaster session."
- "I will allow you to merge attributes of multiple contest participants ... to create 4-18 new contest
  participant-hybrids ... Do not start the contest just make the hybrids"
- "I want usage consumption cut to the bone with minimal effect to claude quality. Or at least well struck
  bargains of quality drops."
- "Each stackable has its own quality floor that you decide in the moment. (quality floors are vital, do not
  forgo them out of laziness)"
- "literally run long long screenings on fable, Like really long."
- "Record your tests well to it would be a shame to loose this memory."
- "combine multiple into systems. Do good novel reshuffling of old concepts"
- "if we can massively improve the quality of Claude with something that doesn't take up much usage at all we
  may also need to use that stackable so we have a quality claude to work with in the first place"
- "do not worry about the contest yet."
