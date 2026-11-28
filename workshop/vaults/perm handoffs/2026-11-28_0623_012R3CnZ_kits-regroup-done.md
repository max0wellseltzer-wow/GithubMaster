---
date: 2026-11-28 06:23
session: 012R3CnZTvkuFb29remYmZy1
repo: GithubMaster
branch: claude/modest-einstein-umlgh7 (PR #58, against master)
started: by Max's ask, from 2026-11-27_1825_012R3CnZ_kits-regroup.md
---

# Done: the kits sorted into five groups

The handoff `2026-11-27_1825_012R3CnZ_kits-regroup.md` is done. PR #58 holds it.

## The groups (Max agreed, 2026-11-27)

| Group | Kits |
|---|---|
| `kits/find/` | fractal, graphify, index, reads, recall, route |
| `kits/shrink/` | rtk, trim, caveman |
| `kits/remember/` | memory, packet, savepoint, compact, shutdown, obsidian, templates |
| `kits/limit/` | budget, cache, deny, goal, plugins, tools, skills, subagents, run |
| `kits/test/` | tests, lift, bisect, ledger, stop |

- Max picked the "refined" set: ledger is in `test/` (it records runs) and cache is in `limit/` (prompt-cache cost).
- `run` and `stop` came from master after the groups were agreed. Claude placed them: `run` in `limit/`, `stop` in `test/`
  beside lift. Max can move them.
- Old paths: option (b). Stacks keep a path, and an old path a workspace recorded still works.

## How paths work now

- One lookup: `loadout/settings_merge.py` `find_piece(name)`. It finds a piece by its name (`rtk.base`) at any depth
  under `loadout/`. A path (`kits/rtk/rtk.base`) is read by its last part. presetGHM, applyGHM (`where()`),
  readyGHM, doctor and the bench all use it.
- Installers find `loadout/` by its name: `G = next(p for p in HERE.parents if p.name == "loadout")`. They do not
  use `HERE.parents[2]`.
- A hook that runs from GithubMaster and needs another piece loads settings_merge only when a `loadout/` folder is
  above it. Once installed in a workspace it reads the files beside it. Examples: `trim_diff.py`, `compact_seal.py`.
- checkup's `shape` check now flags a kit that sits directly in `loadout/kits/<thing>/`: a new kit goes into a group.

## Rules found the hard way (2026-11-27 and 28)

- Editing `.claude/settings.json` is denied until Max allows it. A script that rewrites files is also refused when
  its file list includes `.claude/` or `config/`. Leave both out of bulk rewrites, edit `.claude/settings.json`
  with the Edit tool once allowed, and never touch `config/` (the checks list is protected).
- Other branches keep adding pieces in the old flat folders (`kits/budget/budget.lean`). Each merge of master
  then needs: `git mv` the new piece into its group, rerun the path rewrite on `loadout workshop README.md`,
  rebuild the map (`python workshop/bench/benchGHM.py --map`), and take master's side of `STACKS.md`, `PIECES.md`
  and the canvas before rebuilding.
- Leave out of path rewrites: `workshop/archived/`, `workshop/research/`, `workshop/vaults/perm handoffs/`,
  `workshop/vaults/sources/`.

## Proof at the last head

presetGHM selftest OK (178 presets). applyGHM selftest OK. benchGHM selftests all ok. Checkup 1 fault and doctor 2:
the same as master. The commit gate passed on every commit. All 6 GithubMaster hooks fire from their new paths.
