type: experiment
status: closed 2026-11-27 (cloud session 012R3Cnd)

# 22-cave: caveman always on, by hook, or not at all?

## Max's ask (verbatim)

"I do not think githubmasters best stacks are using /caveman skills nearly enough. Write hooks that cause far more
optimal /caveman skill usage and then do serious and numerous experiments to find out if the cave man skills need to
be stacked on permanently to our best usage saving stacks or if they should have hooks or other hard code to activate
them. Or if we should have any at all. apply the best upgrades to new stacks and maps and presets"

## What was known before (not redone)

- Ticket 20 (sonnet, long work task, tools on): every caveman mode cost more than caveman off; t20-pc (ultracave +
  context7) about 8% over lean-long.
- 21-e3 (haiku, 1-3 turn replies Max reads): no caveman arm saved after its own load. Cause: the ruleset is a fresh
  cache write every session. Terse arms lost facts (ultra must-say 7/12, plain 10/12). Open: "on a long interactive
  session (many replies on one cached write) it may cross over: unmeasured".
- Found this session: in both earlier harnesses later turns were `claude -p --resume`, and a resume fires
  SessionStart again: the caveman plugin put its whole ruleset in once more on every later turn. A real session
  does not resume each turn. 22-cave's E1 feeds one live process (stream-json), so hooks fire as in a real session.

## The hooks built (`loadout/kits/shrink/cave/cave.hook`)

| mode | what | load |
|---|---|---|
| micro | one terse rule at start, /clear and compaction (never on resume), with the floor that keeps facts: numbers, paths, commands verbatim, every id glossed | 396 bytes, once |
| late | nothing until prompt 4; then the rules once (micro, or caveman's own ultracave SKILL.md). A short session never pays | 0 or 2.5 KB, once |
| gate | a question for the owner (not a work order, by code) gets one line: answer first, gloss every id, how-to in numbered steps | 205 bytes, per question |

The caveman plugin itself: 2.5 KB (ultracave) to 4.7 KB (caveman) at every start AND every resume, plus a reminder on
every prompt.

## E1: ten-turn sessions Max reads (cave-task/)

Two sessions of 10 of Max-style prompts each, in one live session (`cave_exam.py`): `readme` (context: GithubMaster's
README; asks, how-tos, one commit message) and `e3` (context: the 21-e3 page; asks). Each turn has one MUST fact. A
sonnet judge, blind to the arm, grades every turn: must, plain (every id glossed), prose (work turns). Haiku, 6 runs
an arm a session, arm order rotated. A sonnet follow-up on the arms that matter.

| arm | what |
|---|---|
| none | no output style, caveman off |
| concise | lean-long's reply settings (Concise output style), caveman off: the baseline |
| ultra | concise + caveman plugin ultracave (lean-long as on Max's PC) |
| cave | concise + caveman plugin, mode caveman (= lite = full) |
| micro | concise + cave.hook micro |
| micro-bare | cave.hook micro, no Concise style: does micro replace it? |
| late | concise + cave.hook late, rules = ultracave, from prompt 4 |
| ultra-gate | ultra + cave.hook gate: does the gate win back caveman's lost facts? |
| micro-gate | concise + micro + gate |

## E2: the long work task, tools on (ticket 20's long-cloud-exam, sonnet, 3 runs an arm)

Arms are presets: `lean-long` (caveman off in the cloud), `t22-ultra` (lean-long + caveman plugin), `t22-micro`,
`t22-late`, `t22-micro-gate` (lean-long, caveman off, + cave.hook). Graded by the task's own hidden tests and keys.

## Expected (written before any result was read)

- E1: ultra and cave cut output against concise, but their total over 10 turns is within noise of concise or above
  it (the load is paid at start; Concise already cuts most filler). micro costs at most concise's cost and keeps
  must-say as well as concise. late = concise on turns 1-3, ultra-like after. gate raises plain-words for ultra.
- E2: no cave arm beats lean-long beyond its range; micro and late tie; ultra costs a few % more.
- If both hold: caveman is NOT stacked on permanently; the best stacks get cave.hook micro at most (it costs ~100
  tokens once), and the plugin stays off in them.

## Results

### E1 (2026-11-25, haiku-5-5, 108 sessions of 10 turns, list $; judge sonnet; rows: `cave-task/e1-haiku.jsonl`)

Six sessions lost their grade (the sonnet judge hit the account's weekly limit at 06:19); their costs stand, their
marks are left out (runs column = graded sessions). The gate arms ran an earlier, looser question classifier.

| arm | runs | $ turn 1 | $ 10 turns | vs concise | range ($ 10 turns) | out/turn | must | plain | turn 1 vs concise | turns 5-10 vs concise |
|---|---|---|---|---|---|---|---|---|---|---|
| concise (baseline) | 12 | 0.00137 | 0.00690 | 0 | 0.00626-0.00850 | 250 | 117/120 | 50/120 | 0 | 0 |
| none | 12 | 0.00166 | 0.00815 | +18% | 0.00704-0.01074 | 362 | 106/110 | 63/110 | +21% | +22% |
| ultra (plugin) | 11 | 0.00192 | 0.00760 | +10% | 0.00692-0.00938 | 216 | 104/110 | 57/110 | +40% | +11% |
| cave (plugin) | 10 | 0.00223 | 0.00798 | +16% | 0.00728-0.00996 | 213 | 95/100 | 50/100 | +62% | +13% |
| micro | 10 | 0.00132 | 0.00696 | +1% | 0.00645-0.00760 | 279 | 99/100 | 50/100 | -4% | +8% |
| micro-bare | 12 | 0.00108 | 0.00657 | -5% | 0.00560-0.00788 | 272 | 116/120 | 55/120 | -21% | +6% |
| late | 12 | 0.00115 | 0.00733 | +6% | 0.00679-0.00801 | 263 | 115/120 | 56/120 | -16% | +11% |
| ultra-gate | 12 | 0.00163 | 0.00966 | +40% | 0.00911-0.01084 | 357 | 117/120 | 61/120 | +19% | +57% |
| micro-gate | 12 | 0.00130 | 0.00779 | +13% | 0.00727-0.00834 | 316 | 118/120 | 43/120 | -5% | +27% |

Reading:
- The plugin always on does NOT cross over on a long session: ultra and cave still cost more on turns 5-10 (+11%,
  +13%) after paying +40% / +62% on turn 1. They cut output 14-15% and drop facts (must 94-95% vs 97.5%). 21-e3's
  open question is closed: COSTS, also on 10 turns, also without the resume re-load.
- micro ties concise (+1%); micro without the Concise style ties too (-5%, ranges overlap) and is cheapest at
  turn 1 (-21%): a 396-byte rule does the Concise style's job for less load. late ties (+6%).
- gate COSTS (+13%, +40%): the extra line makes replies longer (out/turn 316-357) and plain-words does not rise.
  Rejected.
- The Concise output style itself is worth keeping: none costs +18%.
- Output is a small share of a turn's bill here (the context re-read is the rest), which caps what any reply-style
  lever can save: the best arm is within 5% of concise.

### E2 (sonnet, long work task)

First attempt 2026-11-25 06:18-06:23: VOID. Every session answered "You've hit your weekly limit"; its 150 rows in
`workshop/bench/usage.txt` (arms lean-long and t22-*, 0 tokens, 0/10) are not results. Rerun 2026-11-27, reduced
to lean-long, t22-ultra, t22-micro, 2 runs each (late and gate tied or lost in E1).

Rerun 2026-11-27 (sonnet-5-5, long-cloud-exam, list $; every run 10/10 checks, one compaction each; rows in usage.txt
from 2026-11-27T05:04). t22-micro-bare = lean-long without the Concise style, cave.hook micro in its place.

| arm | runs ($) | median | vs lean-long | range apart? |
|---|---|---|---|---|
| lean-long (caveman off) | 0.754 0.791 0.848 | 0.791 | 0 | - |
| t22-micro | 0.706 0.744 0.824 | 0.744 | -6% | no: TIE (cheapest median) |
| t22-micro-bare | 0.816 0.848 | 0.832 | +5% | no: TIE (dropping Concise does not pay on work) |
| t22-ultra (plugin on) | 0.836 0.837 0.881 | 0.837 | +6% | no, but every run above lean-long's median; ticket 20 found +8%: COSTS |

## Against the expectation

E1 held: ultra and cave cost more; micro and late tie; Concise is worth keeping. gate was expected to win facts
back and did not: it lengthened replies. E2 held: no cave arm beats lean-long beyond its range; ultra costs ~6%.

## Verdict: hook, not permanent; and not the plugin

1. Caveman stacked on permanently (the plugin, any mode): NO. It costs more in every test now (21-e3 short replies,
   22-cave 10-turn reading sessions, ticket 20 and 22-cave long work) and drops facts.
2. Caveman by hook: YES, as cave.hook micro: a tie or better everywhere, facts kept, ~100 tokens once. `late` ties
   and is not needed once micro is on; `gate` costs and stays off.
3. None at all: also a tie. micro is kept because it is the one terse form that costs nothing and Max wants terse.

Applied: `lean-long` itself (Max, 2026-11-27, option A: "I choose A"): plugin off (CAVEMAN_DEFAULT_MODE=off), cave.hook
micro added. The interim preset lean-long-cave was the same thing and is removed. Stack `lean-cave` (lean + cave.hook
micro), piece `kits/shrink/cave/cave.hook`. Then the other five (Max, 2026-11-27: "yes make the switch for the other 5 as well"):
lean-lang, ultra-cloud, syn-delta-brief, syn-focus-brief, syn-indra-receipts: plugin off, cave.hook micro added.
No working preset runs the caveman plugin now; only the t20-* and t22-ultra bench arms do, on purpose.
