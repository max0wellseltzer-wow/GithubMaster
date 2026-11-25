type: experiment
status: running 2026-11-25 (cloud session 012R3Cnd)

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

## The hooks built (`loadout/kits/cave/cave.hook`)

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

(filled in when the runs end)
