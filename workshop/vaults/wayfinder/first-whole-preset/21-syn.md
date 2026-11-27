type: experiment (synergy lab: Max's languages cross-bred into stacks, tested across a /clear)
status: closed 2026-11-27 (written 2026-11-24 by experiment agent `syn`, cloud session 012R3Cnd; pre-registration first, results below)
blocked-by: 17, 20 (their results are not redone here)

# Synergy: the languages bred together, tested where they claim to save (across sessions)

## Question (one falsifiable sentence)

Does any of three stacks that cross-breed Max's languages (indra, ops-lean, receipt-cage, longrun) on top of
`lean-long` make the stop-and-resume task (`read-task/wide-resume-exam.toml`: session 1, then a fresh session 2
that must find the handoff) cheaper than `lean-long`, with every run RIGHT: all 3 of its haiku runs under all 3
`lean-long` runs?

## Burned (measured already, not rerun)

- Single languages listed or forced, on one long session (ticket 20): none beat `lean-long`; compact.indra a tie.
- sutra + indra forced together, longrun forced, caveman modes (ticket 20): cost more than `lean-long` or tied.
- The 20 race entries and lean-long against bare on the wide task (ticket 17).
So no arm here is a single language, and none is the long one-session task: every arm is a cross of two or more,
and the task has a session boundary, which is where ops-lean, indra and receipt-cage say their saving lives.

## Pre-registration (written before any run)

| Arm | What is crossed | Pieces on top of lean-long | Predicted |
|---|---|---|---|
| `syn-indra-receipts` | indra (compaction as L0/L1) x ops-lean (600-token brief) x receipt-cage (packet lines checked) | compact.indra, packet.handbrief, packet.receipts | TIE or COSTS: compaction is rare on haiku here; the receipt check adds start text |
| `syn-delta-brief` | ops-lean patchsave x indra `was` lines (handoff as a chain of deltas) | packet.handbrief, packet.delta | TIE: session 2 gets one more block |
| `syn-focus-brief` | longrun focus.py over README and the piece map x ops-lean brief | packet.handbrief, recall.focus --path README.md --path workshop/maps/PIECES.md | COSTS: up to 1,500 tokens a prompt, unless it removes a README read |

Overall prediction: no arm wins by the rule (all 3 runs under all 3 lean-long runs). Model haiku, 3 runs an arm.

Armed tripwire (fascination-forge "plant the truth"): `bare`, 2 runs, on the same task. Tickets 17 and 20 found
lean-long -24% against bare on every task measured. If on haiku wide-resume the bench does not show lean-long
under bare, it cannot see an effect of that size here and every arm's verdict is VOID. The 2 bare runs and the 3
lean-long runs are also the noise floor (no E0 file was found). Cap: $8 at list price.

## The ranked list (brainstorm, 2026-11-24; ranked by expected long-term saving per cost to test)

Saving: how often it pays (every session, every /clear, every recall) times how much. Test cost: what must be built
plus bench dollars. "Built" = a preset of this ticket, from pieces on this branch. None of the unbuilt ones exists.

| # | Candidate (new cross) | Languages and skills crossed | What it does | Test cost | Why this rank |
|---|---|---|---|---|---|
| 1 | `bench.starve`: the forge's tripwire inside the bench | fascination-forge x ticket 17's rule | finals refuse a winner unless (a) a planted-waste arm (`ledger.armed`, card 8) shows up as dearer and (b) the gap beats the bare-vs-bare spread by 3 s.e. | code over usage.txt; 2 bare runs a sheet | stops every false adoption, for all later tickets, at almost no cost |
| 2 | `syn-delta-brief` (built) | ops-lean patchsave x indra `was` lines | handbrief plus a delta chain a commit range | 0 to build; 3 runs | every /clear pays; smallest added text |
| 3 | `syn-indra-receipts` (built) | indra x ops-lean x receipt-cage | compaction written as L0/L1; handbrief; every packet line checked against git and transcript before it is trusted | 0 to build; 3 runs | pays at every compaction and every resume; a false packet line costs a whole redo |
| 4 | `syn-focus-brief` (built) | longrun focus.py x ops-lean | each prompt gets <=1,500 tokens of README/map passages; handbrief across the /clear | 0 to build; 3 runs | can remove the README read each session pays; or adds 1.5k a prompt |
| 5 | `bench.lock`: oscillatory pre-declaration lock | oscillatory-stack x receipt-cage | a ticket's prediction is hashed and committed; the bench stamps the sha in each row; an audit flags rows run before the lock | small script; $0 | honest numbers, no rerun of a result told after the fact |
| 6 | `packet.sutra` (card 67 on packet.state) | sutra x packet.state | the code-written packet put in sutra grammar by code (header scope, no articles), never what Max reads | small; a fresh reader recovers 20 packets | ~38% off a text every /clear re-sends; tiny absolute |
| 7 | handbrief `Open` = the falsifier | ops-lean opengate x lift.decider x forge "burn the obvious" | decider's `Falsifier:` line is carried into the brief; the resume runs it first | small code change; 3 runs | a resume that checks first does not redo |
| 8 | `trim.quiet` as a receipt source | trim.quiet x receipt-cage | a passing gate prints one line that is also a cage `look` entry, so "tests pass" in a packet is checkable | small; selftest + 3 runs | the one claim every handoff makes becomes cheap to trust |
| 9 | delta files -> `reads.once` across a /clear | packet.delta x reads.once x trim.diff | session 2 is told which files changed since session 1 read them; unchanged ones come back as one line | medium; resume task | re-reads after a /clear are the second largest repeat |
| 10 | caveman for the person + sutra for Claude's notes | caveman x sutra x lift.reply | caveman only on what Max reads, sutra only in files Claude writes for Claude | needs `skills.forced` (ticket 20 branch) and a read-cost measure | the bench has no reader; ticket 20 says it cannot see this |
| 11 | `agents.braid`: helpers return BRAID-25 in sutra, cage-checked | braid x sutra x receipt-cage x ops-lean isofan | a subagent's return is short and each claim has a receipt | medium; a helper-heavy task | lean-long already sends helpers to haiku; returns re-sent every turn |
| 12 | longrun focus over an indra-corpus core | longrun x indra-corpus | recall.focus with `--path hot.md` (one digest line a doc) plus the raw docs, over brain/handoffs | corpus build by model readers (~$2-5) + blind quiz | recall.focus alone was 3 under the whole memory there; indra-corpus's digest raised a core 8 -> 19/36 |
| 13 | `memory.tiers` + `recall.page` | indra L0/L1 x longrun depthload | L0/L1 byte-stable at start, an L2 section only on a match | cards 53, 47 not built | the "memory laid out like a cache" system of ticket 18 |
| 14 | `sleep.digest` into indra, gated by `memory.indra` | indra x ops-lean wasline x night layer | session folded into tiers by code; checker refuses a second value for a fact | cards 84, 81 | long-term memory without a model writing it |
| 15 | sugram over OPS terms | ops-lean terms x recall.sugram | notes use seal/wasline/nogo; the glossary is ops-lean's term table; focus finds a note by the long meaning | small (glossary form check) | coined terms only pay if they are found again |
| 16 | `compact.seal` with a real /clear in the bench | ops-lean seal x compact.indra | the bench sends /clear when seal speaks, so seal vs compaction can be billed (card 80) | bench change + long task | seal is ops-lean's largest lever (square to linear), never measured |
| 17 | bootcap checker | ops-lean bootcap x index.count x cache.lint | refuses a start over 1.5k real tokens or one that changes between sessions | small | start is re-sent every turn; lean-long's start is not counted against a cap today |
| 18 | glyph handbrief | sutra-glyph x ops-lean | the brief as an image | none | burned in advance by glyph's own page: short prompts gain nothing, never image sutra at small px |

## Results (2026-11-24; haiku, `wide-resume-exam.toml`, 3 sets with the arm order rotated; one run = phase 1 + phase 2)

| Arm | Runs ($ list, modelUsage) | Median | vs lean-long | Right | Compactions a run | Verdict |
|---|---|---|---|---|---|---|
| `lean-long` | 0.080 0.080 0.072 | 0.080 | 0 | 0 of 3 | 2 2 2 | - |
| `syn-focus-brief` | 0.082 0.067 0.075 | 0.075 | -6% | 0 of 3 | 2 1 2 | TIE (ranges overlap); RUIN not testable |
| `syn-indra-receipts` | 0.079 0.082 0.076 | 0.079 | -1% | 0 of 3 | 2 2 2 | TIE |
| `syn-delta-brief` | 0.082 0.090 0.096 | 0.090 | +13% | 0 of 3 | 2 2 2 | COSTS (every run at or over lean-long's dearest) |
| `bare` (tripwire) | 0.092 0.100 0.105 | 0.100 | +25% | 0 of 3 | 3 4 4 | tripwire ARMED: every lean-long run under every bare run |

- Spend: $1.26 list for all 15 runs, of the $8 cap. Every row is in `workshop/bench/usage.txt` (sheet label
  `wide-resume-exam.toml fd814c2aa64f`).
- The tripwire fired as planted: lean-long -20% against bare, ranges apart, the size tickets 17 and 20 found. So the
  bench can see a 20% effect here; it cannot see the 1-6% the two ties show.
- (2026-11-25, found later: these runs fell after compact.probe and index.hash landed, when every bench copy of a
  worktree failed `--selftests`, so this grade failed whatever the answer; see ticket 20, "Grades broken on master".
  The line below is about the grade, not haiku. Rerun on sonnet with the fix.)
- RUIN: haiku got this task WRONG in all 15 runs, bare included (session 2 claims 3 and 4 done, or stops to ask). So
  no arm can be said to keep right answers; a saving on a task nobody passes is not a saving. Verdicts on cost stand
  only as leads. The pre-registered "no arm wins" held.
- WHERE: the bare gap is compactions (3-4 a run against 2) and total tokens (3.0-3.2M against 1.8-2.3M); the three
  crosses did not change the compaction count. The delta chain added tokens in every run (2.2-3.1M).
- Next: the same five arms on sonnet (bare passes this task on sonnet), 3 runs each, about $8-10: only there can
  RUIN be read.

## Results on sonnet (2026-11-25 and 2026-11-27, cloud session 012R3Cnc; same sheet, label `fd814c2aa64f`)

3 valid runs an arm, every run RIGHT (both phases). Runs that hit Max's weekly limit (2026-11-25 06:20 UTC) or
copied the broken grade are left out; one top-up run each for bare and the three crosses was made 2026-11-27.

| arm | runs ($, phase 1 + phase 2) | median | vs lean-long | verdict |
|---|---|---|---|---|
| syn-focus-brief | 0.452 0.452 0.540 | 0.452 | -7% | TIE (ranges overlap) |
| lean-long | 0.399 0.484 0.523 | 0.484 | 0 | - |
| syn-indra-receipts | 0.415 0.528 0.537 | 0.528 | +9% | TIE |
| syn-delta-brief | 0.442 0.602 0.624 | 0.602 | +24% | TIE, leans costlier (as on haiku: the delta chain adds tokens) |
| bare | 0.658 0.859 1.141 | 0.859 | +77% | lean-long WINS (every lean-long run under every bare run) |

- RUIN read: none. Every arm keeps the right answer on sonnet; haiku's 15 WRONGs were the broken grade.
- Verdict, against the pre-registration ("no arm wins"): held. No cross beats lean-long; nothing goes into it.

