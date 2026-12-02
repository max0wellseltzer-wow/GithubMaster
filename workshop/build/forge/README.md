# Forge: a spoken idea to one proven piece

A loose idea, said out loud, goes in. Out comes one piece that a stranger has checked and a bet has settled, or a plan
that stops for Max's review. The workflow is `.claude/workflows/ramble-forge.js`. This folder holds its helper and its
records. Nothing here is read at session start. Nothing is wired to a hook.

| File | Holds |
|---|---|
| `forgeGHM.py` | builds the workflow's args from a profile, names pieces that already sound like the idea (zero tokens), keeps cards |
| `deck.json` | the profiles (how far a run goes) and the stranger deck (who walks the result). Edit it to add your own |
| `cards/` | one card per run (`record`) and `ledger.jsonl`. Made on first use |

## Use it

1. `python -B workshop/build/forge/forgeGHM.py args "<the idea, as loose as you said it>"`.
   It prints the args. It also lists any piece that already sounds close. Read those first (recipes/find-before-build.md).
2. In Claude Code, run the workflow `ramble-forge` with those args. By default it stops after the plan.
3. Read the plan. To change it, run `args` again with `--notes "<what to change>"`. Pass `resumeFromRunId` too,
   so Distill and Scout come back from cache.
4. Happy with it: `--profile build` (or `--stop refine`). The piece is built and committed on a `forge-<slug>` worktree
   branch. It is never pushed or merged.
5. Save the returned object to a file, then run `forgeGHM.py record <file>`. `forgeGHM.py ledger` lists every run.
   A run that stopped at `plan` is marked as waiting on Max's review.

## The phases, and the house recipe each one runs

| Phase | Does | Runs |
|---|---|---|
| Distill | the four questions (outcome, output, done, good enough), the one thing, the kind, who it is for. Too big becomes a map | `recipes/grill-and-quote.md` (open questions, worded for Max's quoted reply) |
| Scout | is it built already; where it sits beside what exists; 2-4 reference pieces as the design system | `recipes/find-before-build.md`, `/triangulate` |
| Plan | the bet (Failed, Why, Change, Moves, Risks), then the MVP, the checks and the claude-usage cost | `/bet-first`, `makeGHM.py steps piece` |
| Build | scaffold and fill, in a worktree, then run the checks and commit there | `makeGHM.py piece`, the main-folder guard |
| Stranger | every stranger in the deck walks it; none sees the others' notes | `deck.json` |
| Refine | fixes what blocks or should change, leaves taste notes for Max, settles the bet in one word | evolveGHM's verdicts |

## Profiles and strangers

`forgeGHM.py deck` lists them. The profiles are `sketch` (1 agent), `scout` (2), `plan` (3, the default), `build` (7),
`gauntlet` (10, with a recipe draft) and `blend`. Strangers you can add with `--strangers a,b`: newcomer, cost, breaker,
future, plain, twin, constitution, other-agent.

**Blend** (`args --blend "<idea A>" "<idea B>"`) takes two ideas and finds the third idea between them
(word1-word2=word3). It coins a word for it and forges that.

**Drift**, shown in the ledger, measures how far the one thing moved from the words of the ramble. 0 means the same
words; 1 means none shared. A high drift is worth a second look: was the idea sharpened, or replaced?

## Check

    python -B workshop/build/forge/forgeGHM.py --selftest
