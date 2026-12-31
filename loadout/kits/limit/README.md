# loadout/kits/limit: what a session may spend or use

Kits here: `agent`, `breath`, `budget`, `cache`, `deny`, `dry`, `goal`, `plugins`, `run`, `scope`, `situations`, `skills`, `slow`, `spend`, `subagents`, `switchboard`, `timebox`, `tools`, `wip`.
Each kit is a folder `<kit>/<kit>.<variant>/` with its code and `install.py`. Install one: `python loadout/kits/limit/<kit>/<kit>.<variant>/install.py <repo>`.
All groups: `../README.md`.

## Limits you can raise

Each is a number in the environment, read when the hook runs. Put it in the workspace's `.claude/settings.json`: `"env": {"GHM_CUT_LINES": "400"}`. A word that is not a number keeps the usual value.

| Setting | Usual | What it holds back | Piece |
|---|---|---|---|
| `GHM_CUT_LINES` | 40 | lines deleted in one go before Claude must ask | `cut.ask` |
| `GHM_LOOP_AFTER` | 3 | the same call with the same answer before it is refused | `loop.repeat` |
| `GHM_PAIDFUSE_LIMIT` | none | paid `claude -p` calls before the owner is asked | `paidfuse.fuse` |
| `GHM_CARD_BYTES` | 6,000 | a helper's reply before it must be a short card (0: no hold) | `subagents.card` |
| `GHM_SUBAGENT_CACHE` | 60 | seconds a helper's start text is reused (0: never) | `subagents.base` |
| `GHM_HANDOFF_SIZE` | 290,000 | tokens held before a new session is proposed | `cache.handoff` |
| `GHM_HANDOFF_FLOOR` | 100,000 | tokens below which an idle session is left alone | `cache.handoff` |
| `GHM_HANDOFF_WAIT` | 3,000 | idle seconds before a sleeping session is woken to write its handoff (only with `GHM_HANDOFF_WAKE=1`) | `cache.handoff` |
| `GHM_CARD_CAP` | 24,000 | characters of a session Haiku reads to write its card | `cache.handoff` |
| `GHM_HAIKU_LINE` | 90,000 | tokens a Haiku session may hold before one message is held back once: over 100,000 Haiku costs five times as much | `compact.haiku` |
| `KEEL_ASK_CHARS` | 9,000 | characters of your earlier words shown at a start | `keel.os` |
| `GHM_RENT_DAYS` | 30 | days without a receipt before a piece is proposed for retiring | `sleep.rent` |
