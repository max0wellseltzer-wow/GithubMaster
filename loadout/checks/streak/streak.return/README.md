# checks/streak/streak.return

The primordial soup's history champion `mizueth` (`added>=4 & streak>=2`,
`workshop/research/2026-12-14_primordial-soup/births/mizueth.py`), made an opt-in piece. PostToolUse on
Edit|Write|MultiEdit: when the edited file is in 2+ of the last 10 non-merge commits and the working tree adds 4+
lines to it against HEAD, one line, once per file per session. It advises; it never blocks. In no preset or stack.

    python -B install.py <repo>
    python -B streak_return.py --backtest <repo>     # the numbers below, on any repo
    python -B streak_return.py --selftest

Bytes per fire: 146 plus the path (277 as hook JSON for a 50-character path). 0 bytes at start.

## Backtest on GHM's own history (2026-12-19)

1,845 non-merge commits, 2026-11-15 to 2026-12-19, 35,956 file edits (the newest 8 commits left out: no future
yet). "Fix" is primordial.py's word list in a later commit's subject that touches the same file within 8 commits.
`--backtest` and primordial.py's own `history`/`world` give the same counts.

| edits | n | a fix within 8 | edited again within 8 |
|---|---|---|---|
| all (base) | 35,956 | 1.2% | 7.3% |
| fires | 630 | 14.9% (94; from 36 distinct fix commits) | 70.6% |
| `streak>=2` alone | 1,019 | 12.0% | 64.3% |
| fires, newest 30% of edits (4.7 days) | 69 (base 0.6%, 4.2%) | 4.3% (3; 2 fix commits) | 62.3% |
| fires since 2026-12-05 (13.9 days) | 222 (base 1.1%, 7.1%) | 11.7% (26; 8 fix commits) | 63.5% |

Fires per day: 18.7 file edits a day in commits (11.7 commits a day hold one). Live it says it once per file per
session, so a session sees fewer.

Read honestly: it predicts that the file will be edited again soon (9x to 15x the base rate in every slice).
As a fix alarm it is weak: the fix hits trace to few commits (36 in all, 2 in the newest slice), and against the
plain streak rule it adds little (14.9% vs 12.0%). Whether the line makes a session finish the work in one pass is
the bench's question; no bench row yet.
