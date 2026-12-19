**A README is already there, and a script writes it, so don't edit it by hand.** `loadout/plugins/README.md:12` says `public/README.md` "is written by `pluginGHM.py build` from the pieces: do not edit it by hand". The code confirms it: `build` puts `readme(plugin)` into `<plugin>/public/README.md` (`loadout/plugins/pluginGHM.py:173`), and `check` exits 1 whenever the file differs from that output (`pluginGHM.py:395-407`). Any change below has to go into `readme()` (`pluginGHM.py:210-247`), followed by `python -B loadout/plugins/pluginGHM.py build`.

## What is here (files I could open)

| File | What it's for |
|---|---|
| `README.md` | The README for the public ghm-lean repo. `build` writes it, and `export` copies it to the exported repo's root (`pluginGHM.py:350-353`). |
| `LICENSE` | The MIT license, © 2026 max0wellseltzer-wow (`LICENSE:1-3`). All four plugins use this one copy: `export` falls back to `ghm-lean/public/` (`pluginGHM.py:351-353`). |
| `icon.png` | The plugin icon (three bars on a dark background). It is shared the same way and exported to `.claude-plugin/icon.png` (`pluginGHM.py:350`). |

I could not list the folder, so other files may be there: NOT CHECKED. I tried `.gitignore`, `ci.yml`, `hooks/hooks.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and `.github/workflows/ci.yml` inside `public/`, and none of them exist.

## How to run it

- Nothing in this folder runs on its own.
- `python -B loadout/plugins/pluginGHM.py build` writes the README (`pluginGHM.py:3`).
- `python loadout/plugins/pluginGHM.py export ghm-lean <folder>` makes the public copy with these files in it (`pluginGHM.py:5`). The folder must be new or empty and outside GithubMaster (`pluginGHM.py:309-312`).

## What depends on it

- `export()` for every plugin: ghm-lean, ghm-guard, ghm-find and ghm-guide (`pluginGHM.py:350-357`). If `LICENSE` or `icon.png` is missing here and a plugin has no copy of its own, export reports `"<plugin>/public/<name> is missing"`.
- `pluginGHM.py check` and the `plugins.drift` hook, which report the README once it differs from what `build` would write (`loadout/plugins/README.md:25-26`).

## Is the existing README stale?

**The hook table matches.** Its 19 rows (`public/README.md:24-42`) line up one for one with the scripts in `loadout/plugins/ghm-lean/hooks.json`, and the "When" column matches each event (for example `recall.absent` runs on PostToolUse, PostToolUseFailure and SessionStart, `hooks.json:50,137,245`). That fits how the code works: `readme()` builds the rows with the same `take()` call that builds `hooks.json` (`pluginGHM.py:214`).

**Smaller points:**
- `compact.window` is listed in `pieces.txt:10` but has no row and no hook. `build` leaves it out, so the README is consistent. Why `build` leaves it out: NOT CHECKED.
- I did not compare each row's wording against the docstring in each piece's `install.py`: NOT CHECKED.
- The README has no "Fast mode" section. That is correct only if no ghm-lean hook has a C++ version (`pluginGHM.py:237-243`). `native/README.md:13-15` lists only `guard.cpp`, `find.cpp` and `guide.cpp`, which suggests none does. I did not read the `.cpp` files themselves: NOT CHECKED.

**What's missing, for what you asked:** the README says nothing about which files the exported repo contains, or about its CI and changelog, even though `export` writes them (`pluginGHM.py:300-301, 346-366`). The diff below adds that section. Apply it through `readme()`, not by hand, or the next `build` will overwrite it:

```diff
--- a/loadout/plugins/ghm-lean/public/README.md
+++ b/loadout/plugins/ghm-lean/public/README.md
@@ -44,6 +44,20 @@
 Each script's docstring is its documentation; each runs `python <script> --selftest`.
 
+## Files
+
+| Path | What |
+|---|---|
+| `hooks/hooks.json` | every hook above, as Claude Code loads it |
+| `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | the plugin and its one-plugin marketplace |
+| `.claude-plugin/icon.png` | the icon |
+| `loadout/plugins/run.sh` | every hook's launcher: finds a Python 3.9+; `--check` at session start |
+| `loadout/kits/hookkit.py` | what the hook scripts share: read the event, find the checkout, answer |
+| `loadout/kits/...`, `loadout/checks/...` | the hook scripts, one folder per hook |
+| `.github/workflows/ci.yml` | every hook's selftest on Linux, macOS and Windows, Python 3.9 and 3.13 |
+| `CHANGELOG.md` | releases |
+
 ## Data
 
 The hooks read the event Claude Code gives them, the repo and, for some, the session's transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no hook uses the network.
```

Sources for each new row: `hooks.json` (`pluginGHM.py:346-348`), the manifests (`pluginGHM.py:358-366`), the icon (`pluginGHM.py:350`), `run.sh` and `hookkit.py` (`pluginGHM.py:320`, `loadout/plugins/README.md:8`, `README.md:154`), the CI matrix (`pluginGHM.py:273-274, 290-293`) and the changelog (`pluginGHM.py:295`).

Facts about the folder itself (the shared LICENSE and icon, and that the README is built) don't belong in this README, because it ships to the public repo. `loadout/plugins/README.md:12` already records them.
