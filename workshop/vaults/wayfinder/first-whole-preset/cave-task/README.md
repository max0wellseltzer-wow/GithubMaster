# cave-task: ticket 22-cave's data (2026-11-25 to 11-27)

What is here: the raw rows of ticket 22-cave's E1 test, kept as a record. The findings are in
[36-one-open-session.md](../36-one-open-session.md).

| File | What it is |
|---|---|
| `cave-exam.toml` | two 10-turn sessions of Max-style prompts (README asks, 21-e3 asks), one MUST fact per turn |
| `e1-haiku.jsonl` | 108 sessions (9 arms, haiku, sonnet judge): each turn's reply, cost and marks |

The runner (`cave_exam.py`) and the hook it tested (`loadout/kits/cave/cave.hook`) are not on master: the hook only
tied, and master's own caveman kits (`loadout/kits/shrink/caveman/`) do the same job. Both are on branch
`claude/happy-cori-0oswxy`, commit `ba74e52`. Its one lasting part, one open session per test instead of a
`--resume` per turn, is now `chain_exam.py --live` in `../reader-task/`.
