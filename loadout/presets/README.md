# loadout/presets: whole setups in one file

- `use/`: presets to use (json). Start here.
- `experiments/`: trials, may be dead.
- `archive/`: retired.
- `presetGHM.py`: the program that builds/applies a preset.
- `everywhereGHM.py`: one preset in every folder a session opens on this PC (`on`, `off`, `status`): a user-level
  SessionStart hook that runs `apply --local` in a git folder with no preset yet. Max, 2026-12-07.
Which preset for which situation: root `README.md`, 'Which preset for which situation'.
