---
name: profile-first
description: "A command is slow or seems to hang: profile it (hot.py) and fix where the time goes before parallelizing, caching or raising timeouts."
---

Speed work starts with a profile, not a pool. On 2026-12-04 the gate took 4m37s. A thread pool brought it to 2m45s
and hid the cause. `hot.py` then found it in one run: `settings_merge.find_piece` walked `loadout/` once per piece
name, 307 times on every `import benchGHM`. Walking once per process took the gate to 47 s.

## Steps

1. Time it as it is: `time <command>`. Write the number down; it is the bet's baseline.
2. Profile:
   - a script: `python .claude/skills/profile-first/hot.py -- path/to/script.py ARGS`
   - an import (top-level work runs again in every process that imports it):
     `python -X importtime -c "import MOD" 2>&1 | sort -t'|' -k2 -n | tail` to see which module, then
     `python .claude/skills/profile-first/hot.py --import MOD --path DIR`.
   - a subprocess-heavy run: profile the child that is slow, not the parent that waits.
3. Read the REPEATS lines first. A walk, read or subprocess called hundreds of times usually means a lookup that
   should be computed once and kept.
4. Fix that, keeping behaviour exact. A cache must re-check on a miss, a clash or a moved file, and must not keep
   answers for temp folders that a selftest makes and deletes.
5. Time it again on a warm cache, twice. A first run after a fresh checkout reads from a cold disk and lies; it made
   a 0.11 s import look like 1.1 s.
6. Only now consider parallelism, and give any timed test a rerun-alone fallback (load makes timings fail).

## Not this skill

A hang that is real (a prompt waiting for input, a lock, a network wait) shows as one call with all the time and
no CPU. Look at what it waits on (`py-spy dump` if installed, or the last line it printed), not at the profile.
