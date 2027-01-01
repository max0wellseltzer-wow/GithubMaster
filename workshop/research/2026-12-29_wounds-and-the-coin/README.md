# A piece wakes where it was missed, and a coin says if it helps, 2026-12-29

Max, 2026-12-26: "Do all seven", "used automatically or semi automatically at key points", and nothing may cost Claude more. This is
the first of the ideas after the seven: a piece stays packed until something it would have stopped goes wrong, then wakes in that
project alone; and half the normal sessions run without it. The piece is `loadout/kits/reflex/wound/wound.wake`; its docstrings say how.

## Found

- 108 pieces had no moment. For 15 the failure they stop can be read from a session's own record by code. 93 are left asleep.
- The coin GithubMaster had (`switchboard.trial`) compares dollars. One small piece moves a session's dollars by far less than the
  fifth it can see with 55 sessions a side. The failure the piece is for can be counted, and most show within 10 to 40 a side.
- `moments.py` needed no change: it already lets a piece rest for one session, and the coin uses that.

## Measured (Linux, one container)

| | master | with it |
|---|---|---|
| bytes given to Claude in 12 sessions of 8 ordinary events | 20,293 | 20,293 |
| ms, median of 12: a start / a prompt / before a command / a stop / an end | 305 / 162 / 56 / 361 / 57 | 299 / 159 / 57 / 390 / 73 |
| reading a session of 20 MB, in a process nobody waits for | | 0.2 s |
| model calls | 0 | 0 |

Each of the 15 was played through a fresh install: silent before, woken by its own failure, answering at its moment, and silent in a
session the coin left it out of (the installer's selftest plays them all again). Each sign also has a near miss that must not wake it.

## Not shown

- No session with a model was run, and no real transcript was at hand: how often the signs come in real work, and how often they are
  wrong, only the tosses will say. The signs read English.
- GithubMaster's own folder runs a switchboard and not `moments.base`, so nothing wakes this way there.
- The coin leaves three pieces of advice at a time out of half the sessions until it has its answer: that is its price.
- A cloud session that starts with a new disk forgets its wounds and its tosses.
