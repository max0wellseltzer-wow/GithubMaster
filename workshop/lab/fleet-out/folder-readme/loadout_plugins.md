The README at `loadout/plugins/README.md` is mostly correct, so below is a diff rather than a new file. It adds what's missing: a row for the `native/` folder, a "How to run" section and a "What depends on this" section. It also adds three facts to the existing lines: a hook stands aside when the repo has the piece installed, a hook's own selftest must pass, and `build` deletes a root `plugin.json`.

```diff
--- a/loadout/plugins/README.md
+++ b/loadout/plugins/README.md
@@ -1,28 +1,58 @@
 # Plugins: pieces as Claude Code plugins
 
 Each folder here is one plugin. Its hooks run the pieces' own files in place, so nothing is copied twice.
+A repo that already has a piece installed in `.claude/hooks/` runs its own copy, and the plugin's hook steps aside.
 
 | Path | What | Edited by |
 |---|---|---|
-| `pluginGHM.py` | the builder: `build`, `check`, `export <plugin> <folder>`, `--selftest` | hand |
-| `run.sh` | every hook's launcher: finds a Python 3.9+ on Windows, macOS, Linux; `--check` at start | hand |
+| `pluginGHM.py` | the builder: `build [plugin]`, `check [plugin]`, `export <plugin> <folder>`, `--selftest` | hand |
+| `run.sh` | every hook's launcher: finds a Python 3.9+ on Windows, macOS, Linux; runs the native `ghm` when it holds the hook; `--check` at start (also starts the native build), `--which`, `--native` | hand |
+| `native/` | C++ ports of the hooks in one program, `ghm` (~6 ms vs ~45 ms); `parity.py` proves they give the same answers as Python. See `native/README.md` | hand |
 | `<plugin>/pieces.txt` | the pieces the plugin carries, one per line, as a stack names them | hand |
 | `<plugin>/skills.txt` | optional: `.claude/skills/<name>` per line (each ~50 tokens a session) | hand |
-| `<plugin>/hooks.json` | the plugin's hooks | `build` only |
+| `<plugin>/hooks.json` | the plugin's hooks, with `run.sh --check` first at SessionStart; `export` reads it | `build` only |
 | `<plugin>/public/` | LICENSE and icon.png for the public copy (ghm-lean's are shared by all four). `public/README.md` is written by `pluginGHM.py build` from the pieces: do not edit it by hand | hand, README built |
 | `../../.claude-plugin/marketplace.json` | this repo as a marketplace; the ghm-* entries | `build` only |
 
 | Plugin | What |
 |---|---|
 | `ghm-lean` | savers and the orbit checks |
 | `ghm-guard` | guards, limits, the way back |
 | `ghm-find` | no reread or search paid twice |
 | `ghm-guide` | goal, time box, picked up where left |
 
+## How to run
+
+    python -B loadout/plugins/pluginGHM.py build [plugin]   # write hooks.json, public/README.md, marketplace entries
+    python -B loadout/plugins/pluginGHM.py check [plugin]   # write nothing; exit 1 if build would change a file
+    python -B loadout/plugins/pluginGHM.py export <plugin> <folder>   # standalone public copy; <folder> new or empty, outside this repo
+    python -B loadout/plugins/pluginGHM.py --selftest
+    sh loadout/plugins/run.sh --which     # the Python hooks would use
+    sh loadout/plugins/run.sh --native    # the native program in use and its hooks, or nothing
+    python -B loadout/plugins/native/parity.py   # must end PARITY OK
+
+`GHM_NATIVE=0` turns the native program off.
+
+## What depends on this
+
+- `.claude-plugin/marketplace.json`: `build` writes the ghm-* entries; other entries are kept as they are.
+- `.claude/settings.json` registers this repo as the `githubmaster` marketplace.
+- Every hook command in `<plugin>/hooks.json` runs `run.sh`; the pieces' scripts under `loadout/` are run in place.
+- `export` copies `run.sh`, `loadout/kits/hookkit.py` and, if the plugin has native ports, `native/` into the public copy.
+
 Rules:
 1. A piece is in one plugin only. `build` stops on a piece listed twice.
-2. A piece is kept only when its installer adds hooks and nothing else; `build` prints each one left out, and why.
+2. A piece is kept only when its installer adds hooks and nothing else (env `GHM_OWNER` aside), and each hook script
+   passes its own `--selftest` where it lies; `build` prints each one left out, and why.
 3. After editing a `pieces.txt` or an installer a plugin uses: `python -B loadout/plugins/pluginGHM.py build`.
    `check` exits 1 until then. The `plugins.drift` hook says so after the edit.
 4. A new plugin: make `<name>/pieces.txt`, add its line to `ABOUT` and `KEYWORDS` in `pluginGHM.py`, run `build`.
+5. There is no root `.claude-plugin/plugin.json` (it could name one plugin only): `build` deletes one if it finds it.
```

## What each added line is based on
- **Hook steps aside for an installed piece:** the command starts with `[ -f "$CLAUDE_PROJECT_DIR/.claude/hooks/<name>" ] ||` (loadout/plugins/pluginGHM.py:127-129). You can see it in loadout/plugins/ghm-guard/hooks.json:10.
- **`build`/`check` take an optional plugin name:** loadout/plugins/pluginGHM.py:3-4, 393.
- **`run.sh` modes and native dispatch:** `--native`, `--which` and `--check` are at loadout/plugins/run.sh:5-9 and 69-92. Native dispatch is at run.sh:95-108, and `--check` starts the native build at run.sh:77.
- **The `native/` folder:** described in loadout/plugins/native/README.md:1-5. Timings come from native/README.md:3, and `PARITY OK` from native/README.md:37. `GHM_NATIVE=0` is at native/README.md:29 and run.sh:16.
- **`--check` first in hooks.json, and `export` reads hooks.json:** the `--check` hook is put first at SessionStart (pluginGHM.py:38, 172). `export` reads hooks.json at pluginGHM.py:313, and the docstring says so at pluginGHM.py:19.
- **Export folder rules:** `export` refuses a folder inside the repo or one that isn't empty (pluginGHM.py:309-312).
- **Other marketplace entries are kept:** pluginGHM.py:182-188.
- **What `export` ships:** `run.sh` and `hookkit.py` (pluginGHM.py:320), plus `native/` only when the plugin has ported hooks (pluginGHM.py:321-324).
- **Settings registration:** the `githubmaster` marketplace is at .claude/settings.json:418-422.
- **Rule 2 additions:** `GHM_OWNER` is allowed in env (pluginGHM.py:99-100). The selftest must pass in place (pluginGHM.py:14, 115-116).
- **Rule 5:** `build` removes a root `plugin.json` (pluginGHM.py:401-405, docstring at pluginGHM.py:19).
- **Shared LICENSE and icon:** ghm-guard has no LICENSE of its own (loadout/plugins/ghm-guard/public/LICENSE does not exist), and `export` falls back to ghm-lean's (pluginGHM.py:351-353). So the existing line 12 is correct and stays as it is.

## NOT CHECKED
- **The `plugins.drift` hook (existing README line 26):** I could not find it. It is not in .claude/settings.json, and I did not search further. I left the line unchanged.
- **Files I didn't see:** I could not list the folder, so other files in `loadout/plugins/` or `native/` may be missing from the table. That includes the actual names of the `cases_<plugin>.py` files: `native/cases_ghm-find.py` does not exist.
- **`public/` contents:** I didn't check whether `icon.png` exists in each plugin's `public/` folder, or whether `skills.txt` exists for any plugin other than ghm-lean.
