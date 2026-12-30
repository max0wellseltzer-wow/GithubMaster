# No birth without a moment, and ears, not mentions, 2026-12-26

Max, 2026-12-26: "Do all seven", "its not enough to build all seven, all seven need to get used automatically or semi automatically
at key points", "and implemented into GHM as a part of the building process", and that nothing may cost Claude more. These are
ideas 1 and 4 of the seven. Two parts: `workshop/bench/wakesGHM.py` and `loadout/kits/ears.py`; their docstrings say how they work.

## Where each acts, with nobody asking

| When | What happens |
|---|---|
| a piece is made (`makeGHM.py piece`) | refused until it is said when it wakes; its row is written |
| a piece's install.py is written by hand | the layout guard says once that no row wakes it |
| a commit | the gate refuses a new piece nothing wakes, a moment that cannot come, a piece that says nothing at it or answers ordinary work, and an old piece that lost its moment |
| a GithubMaster session starts, CI runs, `verifyGHM` | the checkup says the same |
| any hook of `moments` or a switchboard answers | who spoke, and how, is kept in the git folder |
| a turn or a session ends, or the next one starts | what Claude did next is decided and added to `~/.githubmaster/wakes.tsv` |
| the checkup runs; `ghm prune`, `ghm moments` are asked | pieces that woke 10 times in 3 sessions and changed nothing are named |
| a session starts, once a week at most | the owner, not Claude, is told of them, with the command that silences them |

## What was found

- 108 of 347 pieces have no moment (`wakesGHM.py asleep`): only a stack or preset someone must know by name holds them, or nothing does.
- `ghm prune` counted a piece as heard when its name stood anywhere in a transcript: the same mistake as the idle count of 2026-12-24.
- The gate never ran the selftest of moments.base: it looks for a function named `selftest`, and that one stood under `__main__` alone. So
  its `moments.json` had fallen behind `guard.running` (the Monitor matcher) on master and nobody was told. A commit with a piece that has no moment
  went through on the first try for the same reason; now the gate runs it. Both mended.

## Measured

| | before | after |
|---|---|---|
| bytes the default setup puts into a session of 12 events | 1,571 | 1,571 |
| the moments hook, ms, median of 30 (before a tool / after a tool / at a prompt) | 68 / 76 / 184 | 67 / 79 / 186 |
| GithubMaster's own switchboard before a Bash call, ms, median of 15 | 302 | 302 |
| model calls | 0 | 0 |

Attacked: 10 fake births (no row, a row that says asleep or left out, no example, a pattern that cannot match, an event Claude Code does not
have, a piece with nothing to say, one that answers everything, a name in a comment, a name in a stack) are refused and an honest one passes;
24 processes in two sessions at once lost and doubled nothing (600 of 600); Windows paths match; a 5 MB command, broken events and lone
surrogates raise nothing; no text of a session is in the tally. One pattern took 0.4 s on a pasted blob and was taken apart (now 0.1 ms).

## Not shown

- `acted on` is a sign: Claude may have done it anyway, and doing it may have been wrong. Two calls sent at once can be misread.
- No session with a real model was run. Windows and macOS only as CI runs them.
- `trim.pointer` and `keel.os`, in the default setup, have hooks of their own, so the ears do not hear them there.
- A starter that code names and never runs passes as a moment. A cloud session's tally goes with its container.
