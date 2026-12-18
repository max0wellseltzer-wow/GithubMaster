---
name: ghm-strings
description: Run GHM's seven one-line checks (hook start bytes, unbenched pieces, hooks per event, Deck never-used, doctor all, morning button, record a dead end) from any workspace.
---

# ghm-strings

IDEAS.md #65-#71 as one script; works where `ghm` is not on PATH (cloud) and with no `jq`.

```bash
S={{GHM}}/loadout/skills/health/ghm-strings/ghm_strings.py
python -B $S hookbytes [REPO]   # #65 largest start-hook outputs (runs each hook with {})
python -B $S unbenched          # #66
python -B $S events [REPO]      # #67
python -B $S decknever [DAYS]   # #68
python -B $S doctorall          # #69
python -B $S morning [--save]   # #70 (--save writes a button: ask first)
python -B $S deadend "<idea>" "<why not>"   # #71
```
Quote the numbers as printed. `python -B $S --selftest` proves the script.
