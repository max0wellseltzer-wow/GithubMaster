The README at `loadout/README.md` is already there, so below are the changes as a unified diff. What it says now is still correct as far as I checked; nothing is stale. What's missing is everything you asked for: what's in the folder, what each file is for, how to run it, and what depends on it.

**One limit to keep:** this README is also a data file. `readyGHM.py` reads it as its table of programs (`loadout/readyGHM.py:44`, `:78-80`). It treats any table row with 5 cells as a program (`:54`) and any row with 3 cells as that program's macOS and Linux commands (`:71`). So every table I added has exactly 2 columns.

```diff
--- a/loadout/README.md
+++ b/loadout/README.md
@@ -1,3 +1,7 @@
-# Programs the pieces run
+# loadout
+
+Everything GithubMaster can put on a workspace, and the tools that put it there. What each file is for, how to run it and what depends on it: after the tables below.
+
+## Programs the pieces run
 
 GithubMaster ships files and hooks, not programs. This table is the one list of the programs its pieces run and
 how each is installed. `readyGHM.py` reads it: before a stack or preset installs a piece, it warns in a banner
@@ -36,2 +40,57 @@
 | hc | | |
 | obsidian | `brew install --cask obsidian` | `flatpak install -y flathub md.obsidian.Obsidian` |
+
+## What is here
+
+Everything that can be put on a workspace, by kind, and at the root the tools that work on one. Each file's
+docstring is its documentation. Every table below this line keeps two columns: `readyGHM.py` reads any row of
+five cells as a program and any row of three as a program's macOS and Linux commands.
+
+| file | for |
+|---|---|
+| `README.md` | this page; its two tables above are the data `readyGHM.py` reads |
+| `ghmGHM.py` | `ghm`, the one command: a thin door into the tools below, plus the dashboard server and JSON API the apps use |
+| `applyGHM.py` | installs a stack in a workspace and records it, or brings it up to date; run alone it is the guide |
+| `doctorGHM.py` | says whether a workspace's pieces are present, current and running; `--ties` lists what GithubMaster needs outside itself |
+| `readyGHM.py` | says whether the programs in the tables above are on this PC: the banner, `--install-tools`, the SessionStart hook |
+| `cloudGHM.py` | makes a fresh cloud container ready; the environment's setup script runs it |
+| `renameGHM.py` | changes a name everywhere it is known; prints every place first and changes nothing without `--do` |
+| `mergeGHM.py` | says what merging two repos would take; changes nothing |
+| `usageGHM.py` | what a workspace's sessions spent, read from Claude Code's transcripts; writes nothing |
+| `mirrorGHM.py` | applyGHM turned around: unapply, adopt, diff, explain, badge, card, name, catalog |
+| `settings_merge.py` | the library every installer imports: adds to a workspace's shared files and never removes anything |
+
+| folder | holds |
+|---|---|
+| `starts/` | makes a new workspace; run by its own script on a new or empty folder, no `install.py` |
+| `guards/` | pieces that refuse an action before it happens |
+| `checks/` | pieces that give a verdict before a session ends |
+| `kits/` | pieces that add a tool, one folder per group; `kits/hookkit.py` is the helper small hooks share |
+| `stacks/` | `<stack>.txt`: a named list of pieces, one per line |
+| `presets/` | `<preset>.json`, whole ways of working; `presetGHM.py` lists, shows and applies them |
+| `practices/` | Max's rulings on ways of working that no hook can enforce |
+| `plugins/` | pieces as Claude Code plugins; `pluginGHM.py build` writes them from each `pieces.txt` |
+
+## How to run
+
+From GithubMaster's root in a clone (`ghm <command>` does the same where it is installed):
+
+    python loadout/applyGHM.py                              # the guide
+    python loadout/applyGHM.py <repo> <stack> [--plan] [--install-tools]
+    python loadout/presets/presetGHM.py apply <preset> <repo> [--install-tools]
+    python loadout/doctorGHM.py <repo>
+    python loadout/readyGHM.py <repo> [--install-tools]
+    python loadout/readyGHM.py --selftest                   # checks this page's tables are still read right
+    python3 -B loadout/cloudGHM.py <folder> [--dry-run]
+
+A piece is installed by `python <piece>/install.py <repo>`; a stack or preset does that for each of its pieces.
+
+## What depends on it
+
+- `readyGHM.py` reads this page at import (`TABLE`, `PROGRAMS`, `NEEDS`); its selftest fails when a row stops parsing or names a piece that is gone.
+- `applyGHM.py`, `presets/presetGHM.py apply` and `ghm ready` run `readyGHM.py` before the first piece is installed.
+- Every workspace a stack or preset was applied to: its SessionStart hooks run `readyGHM.py --start` (and the doctor piece runs `doctorGHM.py`) at their path on this PC.
+- `install/install.sh` and `install/install.ps1` put `ghmGHM.py` on PATH as `ghm`.
+- The cloud environment's setup script is one line that runs `cloudGHM.py`.
+- The Claude Code plugins run each piece's own file at `${CLAUDE_PLUGIN_ROOT}/loadout/...`.
+- The root `README.md` calls this page "the one table" of programs (lines 78, 205-206).
```

**Where each line comes from:**
- **One-line descriptions:** each tool's own docstring: `applyGHM.py:1-8`, `ghmGHM.py:1-5`, `doctorGHM.py:1-12`, `readyGHM.py:1-5`, `cloudGHM.py:1-9`, `renameGHM.py:1-6`, `mergeGHM.py:1`, `usageGHM.py:1-2`, `mirrorGHM.py:1-10`, `settings_merge.py:1-5`, `kits/hookkit.py:1-3`, `presets/presetGHM.py:1-8`, `plugins/pluginGHM.py:1-10`, `stacks/lean.txt:1-7`.
- **Folder descriptions:** the root README's "kinds" table (`README.md:126-135`) and its one-line rule for installing a piece (`README.md:121-122`).
- **What depends on it:**
  - `readyGHM.py:44`, `:78-80`, `:270-271`
  - `applyGHM.py:30-33` and `README.md:207-209`
  - `README.md:289` and `:314`
  - `ghmGHM.py:3`, `:28-29`
  - `cloudGHM.py:7-9`
  - `pluginGHM.py:10`
  - `README.md:78`, `:205-206`

**NOT CHECKED:**
- **The folder's full contents:** I couldn't list `loadout/`, because reading it returns EISDIR. The file list comes from the root README (`README.md:98-110`) plus each file I opened. Files that aren't named anywhere I read would be missing from the table.
- **The folder rows:** I opened none of `starts/`, `guards/`, `checks/`, `practices/`. They come from the root README only, apart from `stacks/` (I read `lean.txt`).
- **Program rows:** I didn't check that each "needed by" entry (`graphify.*`, `fractal.base`, `rebuild.judge`, and so on) matches what the pieces actually run.
