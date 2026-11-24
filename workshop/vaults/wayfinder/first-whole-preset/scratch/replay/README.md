# Replay scripts (2026-11-23)

What tickets 06 (its last section) and 10 were measured with. Only the two `live_window` scripts start a session.

| file | what it does |
|---|---|
| `replay.py`, `cert.py` | first walk: each stored tool result given to a piece's own `reply()`; checked on 8 hand-worked answers. Needs `reads.once`, cut the same day (last copy: commit `3a45b46`) |
| `pass2.py`, `derive.py` | a second pass that uses no piece, and the shares stated from both |
| `table.py` | the walk as one table: requests, and what entered each context between them |
| `lab.py`, `lab2.py`, `lab3.py` | cost ledger, cache misses, least-squares fit, riders, trim sweep, subagents, first window simulation, settings in force |
| `fake.py` | `lab.py` against a made-up table with 11 planted answers |
| `lab4.py` | the first simulation with its assumptions moved |
| `walk5.py`, `lab5.py` | every real compaction measured, and the window search on those values (ticket 10, row 5) |
| `derive2.py` | figures of ticket 10 computed from the result files |
| `live_window.py`, `live_window2.py`, `inspect_live.py` | the live run of ticket 10, row 14, and a turn-by-turn reader of its stream |
| `probe_ps.py` | one live haiku session: does trim.pointer act on a PowerShell output (not yet run to its end) |
| `*.json`, `lab5.txt` | results as run on 2026-11-23 |

Order: `table.py <loadout> table.pkl`; `lab.py table.pkl lab.json`; `lab2.py table.pkl lab.json lab2.json`;
`lab3.py table.pkl`; `walk5.py compactions.json`; `lab5.py table.pkl compactions.json lab.json`.
`table.pkl` (16 MB, rebuilt in about 5 minutes) is not kept.
