# H10.md tidy-up: findings and diff

The note is a census of the graphify worktree taken on 2026-11-17. Many of its claims and line numbers no longer match master. The diff keeps the original census and adds a dated status block, fixes broken paths, and marks discrepancies that have since been closed.

## Broken links
There are no wikilinks. These are path or in-note references that point at something missing:
- **"code in section 9"** (`H10.md:3`): the note uses lettered sections, and the script section is "Script used for counts" (`H10.md:157`). There is no section 9.
- **Templates README** (`H10.md:19`): `loadout/kits/templates/templates.base/templates/README.md` does not exist. The file is now at `loadout/kits/remember/templates/templates.base/templates/README.md:1`.
- **doctorGHM** (`H10.md:60`, `:153`): `loadout/stacks/doctorGHM.py` does not exist. The hook now calls `loadout/doctorGHM.py` (`.claude/settings.json:294`).
- **settings_merge** (`H10.md:176`): `loadout/kits/settings/settings.base/settings_merge.py` does not exist. The file is now `loadout/settings_merge.py`, with `LIMIT` at `:56`.
- **rtk guard** (`H10.md:60`): `kits/rtk/rtk.base/rtk_guard.py` has moved to `kits/shrink/rtk/rtk.base/rtk_guard.py` (`.claude/settings.json:200`).
- **Templates in the layout** (`H10.md:110`): the layout entry `loadout/kits/templates/**` is now `loadout/kits/remember/templates/**` (`guard.py:89`).
- **NOT CHECKED:** the `C:/...` paths (sacred folder, worktree), the 21 loadout READMEs other than templates, and `check_gate.py` / `graph_fresh.py`.

## Tags
H10 has no tags or frontmatter. Neither do its neighbours `H09.md` and `H11.md`, so nothing to fix. The other notes in the folder are NOT CHECKED.

## Repeated text
- **H10 §(d) and Discrepancy 1 vs `H09.md:87`.** Both list the GithubMaster `settings.json` deny entries, and they disagree. H09 counts 17 entries including `.mcp.json`; H10 counts 15 without it. The diff points H10 at H09 instead of letting the two lists drift apart.
- **`H10.md:110` vs `VAULT.md:36`.** Both say a new `.md` page is allowed only under vaults, templates or skeletons. This is minor and left in place.

## Claims that no longer match the repo
- **`config/checks.txt`:** it now has 6 commands (lines 4, 6, 8, 10, 13, 14), not 4.
- **`.claude/settings.json`:**
  - The deny list now includes `Edit(.mcp.json)` and `Write(.mcp.json)` (`:20-21`), so the GAP in §(d) is closed.
  - The deny list is much longer than 15 entries (`:4-153`), and the ask list has 10 entries (`:155-166`).
  - The hooks now include `herdr_guard.py`, `state_packet.py` and `readyGHM.py` (`:220`, `:240`, `:331`).
- **Checkup count:** there are now 30 checks (`checkupGHM.py:1`, `README.md:108`), not 22. `README.md:21` is now a `ghm` table row.
- **`config/twins-allowed.txt`:** it has one entry (`:2`), not none.
- **`config/allowed-new.txt`:** it exists now. `config/do-not-edit.txt` is still missing.
- **Kinds table:** it now has 8 kinds, adding `presets/` and `plugins/` (`README.md:126-135`). Kits now sit inside group folders (`README.md:139`).
- **Stale line numbers:** current values are in the diff's status block. The `checkupGHM.py` line numbers past `:120` are NOT CHECKED.

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H10.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H10.md
@@ -1,5 +1,15 @@
 # H10 GithubMaster rules census
 
-GM = C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc (this worktree). Read-only. No hook, bench or checkup was executed. Counts come from one Python script run with `python -B -` (code in section 9).
+GM = C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc (this worktree). Read-only. No hook, bench or checkup was executed. Counts come from one Python script run with `python -B -` (code in "Script used for counts", below).
 
+**Status 2026-11-30, re-read against master. The census below is kept as taken on 2026-11-17. Changed since:**
+- `config/checks.txt` has 6 commands (lines 4, 6, 8, 10, 13, 14): `workshop/build/makeGHM.py --selftest` and `workshop/build/lookGHM.py --selftest` were added.
+- `.claude/settings.json` deny now holds `Edit(.mcp.json)` and `Write(.mcp.json)` (lines 20-21) among far more than 15 entries (lines 4-153); ask has 10 (lines 155-166). Gap 1 is closed.
+- The SessionStart doctor hook is `$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py` (settings.json:294). Discrepancy 4 is closed.
+- The checkup has 30 checks (`workshop/bench/checkupGHM.py:1`, `README.md:108`), not 22.
+- `config/twins-allowed.txt` has one entry (line 2). `config/allowed-new.txt` exists. `config/do-not-edit.txt` is still absent.
+- `settings_merge.py` is `loadout/settings_merge.py` (`LIMIT` at :56). Kinds are now 8, with `presets/` and `plugins/` (`README.md:126-135`). Kits sit in groups: `loadout/kits/<group>/<thing>/<thing>.<variant>/` (`README.md:139`).
+- Current line numbers: README piece layout :121, docstring rule :123, 1800 s :291, variant rule :378, guards-itself :371-379, hooksPath :381, rebuilds-allowed :264. guard.py docstring :1-39, STARTUP_BUDGET :61, master LAYOUTS :87-91, PROTECTED_LIST/EXTRA_LAYOUT :94-95. dupes_guard.py ALLOWED :41, MACHINE_ALLOWED :42, SKIP :43, CODE :44. benchGHM.py piece rule :28-29. checkupGHM.py `compiles` is at :87; its other cited lines are NOT CHECKED.
+- The settings.json deny list is also censused in `H09.md:87`, which counts 17 entries including `.mcp.json`; this note counted 15 without. Use H09 and the status lines above, not section (d) alone.
+
 ## (a) README.md (GM root)
@@ -18,3 +28,3 @@
 |---|---|
-| loadout/kits/templates/templates.base/templates/README.md:1 | 00 Templates, the starting shape for every note |
+| loadout/kits/remember/templates/templates.base/templates/README.md:1 (was kits/templates/...) | 00 Templates, the starting shape for every note |
 | loadout/practices/README.md:1 | Practices: ways of working no hook can enforce |
@@ -50,3 +60,3 @@
 - `config/twins-allowed.txt` (1 line, line 1): "One name, file or folder pattern per line: a twin Max decided to allow." No entries exist. Only the header.
-- Other config files named by code but absent here: `config/do-not-edit.txt`, `config/allowed-new.txt` (read by `loadout/guards/layout/guard.py:84-85`, `globs()` returns [] when missing, `:189-194`), `config/memory-types.txt`. So the layout guard's protected list and extra-layout list are empty in GM.
+- Other config files named by code but absent here (2026-11-17): `config/do-not-edit.txt`, `config/allowed-new.txt` (read by `loadout/guards/layout/guard.py`, now :94-95), `config/memory-types.txt`. Now: `config/allowed-new.txt` exists; `config/do-not-edit.txt` is still absent; memory-types NOT CHECKED.
 
@@ -57,5 +67,5 @@
 
-GAP: `loadout/checkup` expects `.mcp.json` to be denied. `workshop/bench/checkupGHM.py:226-228` lists `config/checks.txt`, `config/twins-allowed.txt`, `.githooks/pre-commit`, `.claude/settings.json`, `.mcp.json` for Edit and Write. Script result: `Edit(.mcp.json)` and `Write(.mcp.json)` are NOT in the deny list, so `checkupGHM.py` `guards()` would report two faults. Inferred from code; checkup was not run.
+GAP (closed by 2026-11-30): the checkup expects `.mcp.json` to be denied (`checkupGHM.py` `guards()`; cited lines NOT CHECKED). On 2026-11-17 `Edit(.mcp.json)` and `Write(.mcp.json)` were missing; they are now at `.claude/settings.json:20-21`. `H09.md:87` reports them present in its read of GM.
 
-Hooks in the same file (lines 26-113): PreToolUse Edit|Write|MultiEdit runs `dupes_guard.py` and `layout/guard.py`; PreToolUse Bash runs `kits/rtk/rtk.base/rtk_guard.py` and `rtk hook claude`; Stop runs `checks/gate/gate.base/check_gate.py`; SessionStart runs `graph_fresh.py`, `graphify.base+map/graph_map.py`, `rtk_guard.py --start`, and `python -B "C:/GithubMaster/loadout/stacks/doctorGHM.py" --start "$CLAUDE_PROJECT_DIR"` (line 107). Line 107 points at the main checkout, not this worktree.
+Hooks in the same file (now lines 168-381): PreToolUse Edit|Write|MultiEdit runs `dupes_guard.py` and `layout/guard.py`; PreToolUse Bash runs `layout/guard.py`, `kits/shrink/rtk/rtk.base/rtk_guard.py` and `rtk hook claude`; Bash|PowerShell runs `guards/herdr/herdr.verbs/herdr_guard.py`; Stop runs `check_gate.py`, `state_packet.py`, `idle_handoff.py`; SessionStart runs `graph_fresh.py`, `graph_map.py`, `rtk_guard.py --start`, `python -B "$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py" --start` (line 294), `fractal.py hook`, `state_packet.py`, `compact_keep.py --after`, `readyGHM.py --start`. The doctor hook no longer points at the main checkout.
 
@@ -96,3 +106,3 @@
 
-- `rebuilds-allowed.txt`: named at `loadout/guards/dupes/dupes.graph/dupes_guard.py:40` and `README.md:62`. ABSENT from the sacred folder (script check). So no machine-wide twin allowance exists.
+- `rebuilds-allowed.txt`: named at `loadout/guards/dupes/dupes.graph/dupes_guard.py:42` and `README.md:264`. ABSENT from the sacred folder (script check, 2026-11-17; not re-checked). So no machine-wide twin allowance existed.
 
@@ -109,3 +119,3 @@
 
-Master layout (`guard.py:75-81`), where a NEW file may go: `loadout/*.py`, `loadout/*.txt`, `loadout/*.json`, `loadout/*/.gitkeep`, `loadout/*/.gitignore`, `loadout/kits/templates/**`, `loadout/starts/*/*/skeleton/**`, `workshop/bench/*.py`, `workshop/bench/*.txt`, `workshop/vaults/**`, `.git/**`. Nothing at the root. A new `.md` page is refused anywhere except templates, skeletons and vaults. Note: Python `fnmatch` `*` crosses `/`, so `loadout/*.py` matches any depth under loadout (`guard.py:201-202`).
+Master layout (`guard.py:87-91`), where a NEW file may go: `loadout/*.py`, `loadout/*.txt`, `loadout/*.json`, `loadout/*/.gitkeep`, `loadout/*/.gitignore`, `loadout/kits/remember/templates/**`, `loadout/starts/*/*/skeleton/**`, `workshop/bench/*.py`, `workshop/bench/*.txt`, `workshop/vaults/**`, `.git/**`, plus the patterns in `config/allowed-new.txt`. A new `.md` page is refused anywhere except templates, skeletons and vaults (also `VAULT.md:36`). Note: Python `fnmatch` `*` crosses `/`, so `loadout/*.py` matches any depth under loadout (cited line NOT CHECKED).
 
@@ -116,3 +126,3 @@
 - Skipped paths: any path with a dot-folder part, and folders in `SKIP` (`:41`, `:186-187`): archived, archive, 90-archive, node_modules, graphify-out, scratch, __pycache__, venv, dist, build, vendor. Only `.py .js .jsx .ts .tsx .go .rs .java .kt .rb .cs .swift .php` are checked for names (`:42`, `:203-204`).
-- Allowance: `config/twins-allowed.txt` (`:39`, `:101`), currently no entries.
+- Allowance: `config/twins-allowed.txt` (`ALLOWED`, now `:41`), one entry since: `workshop/research/2026-11-25_harness-stacking/fixtures` (line 2).
 
@@ -149,8 +159,8 @@
 
-1. `.mcp.json` not denied in settings.json, but `checkupGHM.py:226-228` expects it (inferred; not run).
-2. `config/do-not-edit.txt` and `config/allowed-new.txt` absent in GM, but read by `guard.py:84-85` and `dupes_guard.py:39` (ALLOWED is twins-allowed, present). Protected list and extra layout are empty.
-3. `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt` absent (`dupes_guard.py:40`; `README.md:62`).
-4. `settings.json:107` calls `C:/GithubMaster/loadout/stacks/doctorGHM.py`, the main checkout, not this worktree.
-5. `README.md:21` says 22 checks; `checkupGHM.py` `CHECKS` has 22 entries (script).
-6. `workshop/bench/benchGHM.py:12` says a new piece needs only `install.py`; `README.md:26-27` says `<thing>.<variant>/` and docstring docs. Both consistent with checkup `shape`.
+1. CLOSED: `.mcp.json` is now denied (`.claude/settings.json:20-21`).
+2. `config/do-not-edit.txt` still absent (read by `guard.py:94`); protected list empty. `config/allowed-new.txt` now exists (`guard.py:95`).
+3. `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt` absent on 2026-11-17 (`dupes_guard.py:42`; `README.md:264`); not re-checked.
+4. CLOSED: the doctor hook runs `$CLAUDE_PROJECT_DIR/loadout/doctorGHM.py` (`.claude/settings.json:294`).
+5. Now 30 checks (`checkupGHM.py:1`, `README.md:108`); the 22 of 2026-11-17 is stale.
+6. `workshop/bench/benchGHM.py:28-29` says a new piece needs only `install.py`; `README.md:121-123` says `<thing>.<variant>/` (kits one group deeper) and docstring docs.
 
@@ -175,3 +185,3 @@
 print("loadout README.md:", len(sorted(GM.glob("loadout/**/README.md"))))
-lim = re.search(r"^LIMIT, LIMITS = (\d+)", (GM/"loadout/kits/settings/settings.base/settings_merge.py").read_text(encoding="utf-8"), re.M)
+lim = re.search(r"^LIMIT, LIMITS = (\d+)", (GM/"loadout/settings_merge.py").read_text(encoding="utf-8"), re.M)  # path as of 2026-11-30; the run used loadout/kits/settings/settings.base/
 print("LIMIT:", lim.group(1))
```
