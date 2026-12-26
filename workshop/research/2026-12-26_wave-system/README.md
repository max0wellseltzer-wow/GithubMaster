# The wave system: does GithubMaster hold when it is turned on itself?

Eleven scripts that test the tools, the documents and the history of this repo. Each has a `--selftest`, except `tank.py`, which
the others share: a throwaway repo with pieces installed, and events told to them. No command is ever run by any of them.

| You want to know | Run |
|---|---|
| does a guard stop good work: past commits replayed as edits | `python -B innocents.py`, `--show WORD` for what it said |
| would a guard's own selftest notice if the guard broke | `python -B forged.py [WORD]`, `--show WORD` for the unnoticed faults |
| does a guard judge the text or the meaning: extra blanks, quotes, comments | `python -B butterfly.py [WORD]` |
| do the pieces of a stack talk over each other or change each other | `python -B crowd.py STACK...`; `--wallflowers`: who never spoke |
| do the documents still tell the truth: dead commands, flags and paths, old numbers | `python -B manual.py gone`, `numbers` |
| do GHM's guards refuse GHM's own instructions | `python -B manual.py refused` |
| what was promised and never done, and what was done and never said | `python -B vows.py` |
| does a change ripple to the files that use it; which parts move together | `python -B ripples.py front`, `beat` |

`innocents`, `forged`, `crowd` and `manual refused` take minutes. After changing a guard, run the first three with its name.

## What they found, 2026-12-26

- **`ghm tune` had called every piece UNMEASURED since 2026-12-18**, the day the bench's log became a folder. Its selftest was green.
  Now it reads the folder, and its selftest asks for one measured piece. `cache.probe --rows`, `ledger.record` and `ledger.warm`
  had the same fault. `manual.py gone` led there: the documents still named the old file.
- **`cut.ask` stopped 18 of 150 edits that had landed and stayed**, mostly for a `# noqa` about layout. Now 5. 28 of 32 pieces
  that listen before an edit stopped none of 100.
- **Four guards could be made to answer nothing at all with their selftest still green**: `guard.worktree`, `guard.emptybody`,
  `guard.running`, `guard.forcepush`. The tests asked the judge inside, never the hook around it. `hookkit.refuses` asks the hook.
  244 of 312 planted faults were noticed before; weakest now `guard.running` and `guard.worktree`, 4 of 8.
- **No guard changes its mind over spelling**: 127 refused commands, each written up to six ways, 20 guards, no flip. The selftest shows the
  instrument does catch a guard that reads text only.
- **Stacks live in peace**: `safe`, `max`, `guarded` and `full`, 81 moments each: at most three pieces spoke at once, 1,462 characters at worst,
  and only `guard.forcepush` and `mainpush.refuse` ever stopped the same call. 162 of 221 pieces said nothing in that day, which
  says the day was ordinary, not that they are dead: `sleepers.py` and `strainGHM.py` ask that.
- **`guard.curlpipe` refuses the README's own install line.** Left as it is: the line is for a person, the guard for a session.
- **`index.defs` had kept its promise and not said so**: benched since, 80 of 80 right either way and 19% cheaper with it. Six promises are still
  owed, the oldest 31 days: `skills.forced`, `skills.lang`, `compact.probe`, `subagents.lean`, `run.long`, `factory.actions`. `budget.fresh` has rows,
  but none where a told session restarts.
- **Changes do not ripple.** A script that uses a changed one moves with it in the same commit (4.3% of looks, 0.9% by chance) or
  not at all: over the next three days 30% change, and 29% from any other hour. So a user forgotten in the commit is not mended later.
- Guards and checks are worked on together (+0.50), kits and the bench in turn (-0.44), against shuffled days.

## Tried, and dropped

The map (`fractal.py find`) taught synonyms from commit subjects, three ways, learnt on the older 65% of commits and asked 442 newer
questions, 221 of them held back: subjects indexed by file (150 found at best, 144 on the same half without), learnt word pairs
(145), a head start for busy files (145, and one fewer on `where-exam`). No real gain: most misses are vague questions no index can
answer. Do not rebuild without a new source of words.
