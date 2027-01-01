# loadout/presets: whole setups in one file

- `use/`: presets to use (json). Start here.
- `experiments/`: trials, may be dead.
- `archive/`: retired.
- `presetGHM.py`: the program that builds/applies a preset.
- `everywhereGHM.py`: one preset in every folder a session opens on this PC (`on`, `off`, `status`): a user-level
  SessionStart hook that runs `apply --local` in a git folder with no preset yet. Max, 2026-12-07.
- Plugins: `keel` and the presets in `use/` switch off, in each folder, the plugins measured to cost text at every start,
  unless the folder needs them (a `vercel.json`, an `expo` package). To keep one: a line `name@marketplace` in the
  folder's `config/plugins-kept.txt`; it is on two starts later. List, prices, why: `plugins.lean`.
Which preset for which situation: root `README.md`, 'Which preset for which situation'.
