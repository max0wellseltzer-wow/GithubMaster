The README at `apps/vscode/README.md` already exists, so below is a unified diff of what's stale or missing in it.

```diff
--- a/apps/vscode/README.md
+++ b/apps/vscode/README.md
@@ -14,4 +14,6 @@
   Right-click a stack to apply it to the workspace; right-click a missing program to install the tools.
-- **Checks by themselves.** The extension checks when VS Code starts, when `.claude/settings.json`,
-  `.claude/settings.local.json`, `CLAUDE.md` or `config/stack.txt` change, and every few minutes.
+- **Checks by themselves.** The extension checks when VS Code starts, when `.claude/settings.json`,
+  `.claude/settings.local.json`, `.claude/preset.txt`, `CLAUDE.md` or `config/stack.txt` change or are saved,
+  when workspace folders are added or removed, when a GithubMaster setting changes, when a GithubMaster
+  terminal closes, and every few minutes.
 
@@ -61,11 +63,37 @@
 - `README.md`: this page, which is also the Marketplace page.
 - `package.json`: the extension manifest: commands, menus, settings, and the activity bar box.
 - `package-lock.json`: pins the versions of the one dev tool (`@vscode/vsce`).
-- `extension.js`: the entry point; starts everything.
+- `extension.js`: the entry point: makes the status bar item and the tree, registers the commands, starts the
+  watchers and runs the first check; on shutdown it stops the dashboard if it is running.
 - `.gitignore`: keeps `node_modules/` and built `.vsix` files out of git.
-- `.vscodeignore`: keeps the tests, the lock file and the folder notes out of the package.
+- `.vscodeignore`: keeps the tests, `node_modules/`, built `.vsix` files, `.vscode/`, the lock file, the two
+  ignore files and the folder notes (`src/README.md`, `media/README.md`) out of the package.
 - `src/`: the code, one file per job. See `src/README.md`.
 - `media/`: the activity bar icon. See `media/README.md`.
 - `test/`: the unit tests, run with `npm test`. See `test/README.md`.
 
+## Build and test
+
+From `apps/vscode`:
+
+```
+npm ci                                              # the one dev tool, @vscode/vsce
+npm test                                            # node --test "test/*.test.js"; no VS Code needed
+npx vsce package --no-dependencies --skip-license   # the .vsix, in this folder
+```
+
+The CI and release workflows run exactly these lines. Install the `.vsix` in VS Code with
+**Extensions: Install from VSIX…**.
+
+## What uses this folder
+
+- `.github/workflows/ci.yml`, job `apps`: on every push to master and every pull request, runs the three
+  commands above and uploads the `.vsix` as the `githubmaster-vscode` artifact.
+- `.github/workflows/release.yml`, job `vscode`: on a `v*` tag, builds the `.vsix` and attaches it to the draft
+  GitHub release. Nothing is published to the Marketplace from there.
+- `apps/README.md`: lists this folder and how to start it.
+
+The extension itself needs `ghm` (`loadout/ghmGHM.py`): it runs `ghm api …` for JSON and other `ghm` commands for
+the rest, and keeps no copy of GithubMaster's own logic.
+
 ## License
```

## Why each change

**Out of date**
- **Watched files** (`README.md:15-16`): the README leaves out `.claude/preset.txt`, but the code watches it (`src/vscWatch.js:8-9`). The code also checks again in more cases than the README lists:
  - when a watched file is saved (`src/vscWatch.js:61-63`)
  - when workspace folders change (`src/vscWatch.js:57-60`)
  - when a `githubmaster` setting changes (`src/vscWatch.js:64-69`)
  - when a GithubMaster terminal closes (`extension.js:23-28`)
- **`.vscodeignore` line** (`README.md:66`): the file also leaves out `.vscode/**`, `node_modules/**`, `*.vsix` and its own two ignore files (`.vscodeignore:1-9`).
- **`extension.js` line** (`README.md:64`): "starts everything" is vague. What it actually does is at `extension.js:1-3` and `extension.js:12-36`.

**Missing**
- **How to build and test:** the README never says. The test script is at `package.json:213-215`. The packaging command is the one both workflows use (`.github/workflows/ci.yml:146-151`, `.github/workflows/release.yml:81-84`).
- **What uses this folder:**
  - CI job `apps` (`.github/workflows/ci.yml:138-155`)
  - release job `vscode` (`.github/workflows/release.yml:74-88`), which publishes to no marketplace (`.github/workflows/release.yml:3`)
  - `apps/README.md:13`
- **What the extension needs:** it runs `ghm`, either from the PATH or as `loadout/ghmGHM.py` (`src/vscCli.js:1-4`, `src/vscCli.js:104-106`, `extension.js:3`).

**Checked and still correct**
- The commands table (`README.md:22-36`) matches the palette commands in `package.json:56-122`. The four "Here"/statusClick commands are hidden from the palette (`package.json:145-162`), so leaving them out is right.
- The settings table (`README.md:48-52`) matches `package.json:183-211`.
- The `ghmGHM.py` lookup in Requirements (`README.md:40`) matches `src/vscCli.js:2-3`.

## NOT CHECKED
- The status bar words and what clicking them does (`README.md:9-11`): I didn't read `src/vscBar.js` or `src/vscActions.js`.
- The tree's Workspace/Stacks layout (`README.md:12-14`): I didn't read `src/vscTree.js`. The right-click menu items do match `package.json:170-181`.
- The trust rules (`README.md:56-57`): I didn't read the code that enforces them. Only the manifest's "limited" support is confirmed (`package.json:32-37`).
- Whether a `.vscode/` folder exists here: `.vscode/launch.json` doesn't exist, and I couldn't list the directory.
- Whether `ghm serve` is what Open dashboard runs (`README.md:32`).

## Related problems in other files
These are outside this README, so they're not in the diff:
- `apps/README.md:13` says the extension does "doctor on save". The code only re-runs the status check on save (`src/vscWatch.js:61-63`); the doctor is a separate command (`package.json:73-75`).
- The same line gives `npx @vscode/vsce package` without `--no-dependencies --skip-license`, which the workflows pass. I didn't check what happens without those flags.
- `media/README.md:3` says the icon also appears in the list of extensions. But `package.json` has no top-level `icon` field; `ghm.svg` is only used for the activity bar (`package.json:44`).
