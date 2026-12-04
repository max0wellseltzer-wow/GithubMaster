No README exists in `loadout/presets/archive/t20/` (reading it returned "File does not exist"), so below is a new one written from scratch. I can't list folders, so I only know about the five preset files I opened by name. The folder may hold more files; I could not check.

```markdown
# t20: archived ticket 20 arms

Bench arms from ticket 20, run on the long task. Each one is the baseline `t20-pc` (lean-long with the caveman
and context7 plugins on, as on Max's PC) with one thing changed. They were archived on 2026-11-29 because each one
lost to bare in every exam it ran, scored by cost per RIGHT answer (`../README.md`). They were kept, not deleted,
because one of them may hold a trait worth reusing. The folder name matches `experiments/t20/`, where they came from.

## Files

| File | What it is |
|---|---|
| `t20-pc.json` | the baseline: lean-long with caveman (ultracave) and context7 switched on in the repo, so they load wherever it runs |
| `t20-cave-full.json` | t20-pc with `CAVEMAN_DEFAULT_MODE=full` instead of ultracave |
| `t20-cave-lite.json` | t20-pc with `CAVEMAN_DEFAULT_MODE=lite` instead of ultracave |
| `t20-cave-megacave.json` | t20-pc with `CAVEMAN_DEFAULT_MODE=megacave` instead of ultracave |
| `t20-plug-madhan-reducer.json` | t20-pc plus the plugin `claude-token-reducer@Madhan230205-claude-token-reducer` switched on, with no setup step run. Archived later by the same rule |

The four arms list the same 13 pieces (deny.base, tools.lean, rtk.base, plugins.lean, graphify.base,
fractal.base, fractal.rules, trim.pointer, packet.state, cache.keep, compact.base, subagents.base, plugins.on),
the same limits and the same 6 workflow steps. Only `CAVEMAN_DEFAULT_MODE` or the plugin list differs.

## How to run

Presets are found by file name anywhere under `loadout/presets/`, so you don't need to type `archive/t20/`:

    python loadout/presets/presetGHM.py show  t20-cave-lite
    python loadout/presets/presetGHM.py apply t20-cave-lite <repo> [--install-tools]

Some things must be done by hand first (each file's `outside` lists them):
- Install the plugins it switches on: `claude plugin marketplace add JuliusBrussee/caveman`,
  `claude plugin install caveman@caveman`, `claude plugin install context7@claude-plugins-official`.
  For the reducer arm, also install `claude-token-reducer@Madhan230205-claude-token-reducer`.
- When the first session asks whether to use the graphify server in `.mcp.json`, answer yes.

## What depends on it

- `presetGHM.py` finds these files by name with `rglob`. A preset name must be unique under `loadout/presets/`,
  so a copy with the same name in `experiments/` would stop `list` and `apply`.
- `../README.md` names the caveman arms and `t20-plug-madhan-reducer` as archived.
- The bench's usage rows for these arms are referenced by the cost-per-right study
  `workshop/research/2026-11-28_cost-per-right/README.md`.
```

**Where each claim comes from:**
- **No README here:** reading `loadout/presets/archive/t20/README.md` returned "File does not exist".
- **Why these were archived, and that they still apply by name:** `loadout/presets/archive/README.md:3-7`. The caveman arms and the reducer arm are named at lines 13 and 15-16.
- **What each file is:** the `for` line in each file:
  - `t20-pc.json:3`
  - `t20-cave-full.json:3`
  - `t20-cave-lite.json:3`
  - `t20-cave-megacave.json:3`
  - `t20-plug-madhan-reducer.json:3`
- **Mode and plugin settings:**
  - The caveman mode is set at line 29 of each cave file. The reducer arm keeps `ultracave` (`t20-plug-madhan-reducer.json:29`).
  - The pieces are at lines 5-17 of each file. The extra plugin is at `t20-plug-madhan-reducer.json:17`.
- **Hand steps:** `t20-cave-full.json:57-69`, `t20-plug-madhan-reducer.json:60`.
- **Commands and the name lookup:**
  - Command syntax: `loadout/presets/presetGHM.py:3-5`.
  - Lookup by file name, with an error when a name appears twice: `loadout/presets/presetGHM.py:54-68`.

**NOT CHECKED:**
- **Other files:** whether the folder holds more than these five. I couldn't list it, and the archive holds 35 arms in all (`archive/README.md:11`).
- **Other users:** anything else that refers to these names, such as bench scripts, `usage.txt` or the PIECES map. I couldn't search the repo.
- **The study file:** whether `workshop/research/2026-11-28_cost-per-right/README.md` exists. I didn't open it.
- **The rest of `t20-pc.json`:** I read only lines 1-5, so its pieces and limits may differ from the four arms in ways I haven't seen.
