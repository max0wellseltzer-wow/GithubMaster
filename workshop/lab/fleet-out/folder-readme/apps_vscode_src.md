`apps/vscode/src/README.md` already exists, so below is a unified diff against it. Its 11 file descriptions are mostly right. What it lacks is how to run the code, what depends on it, which modules work without VS Code, and a few things the code does that the lines leave out.

I couldn't list the folder (the Read tool won't open a directory), so whether `src/` holds any files besides these 11 and the README is **NOT CHECKED**.

```diff
--- a/apps/vscode/src/README.md
+++ b/apps/vscode/src/README.md
@@ -1,15 +1,40 @@
 # src
 
-The extension's code. `extension.js` (one level up) wires these files together.
+The extension's code, one file per job. `extension.js` (one level up) wires these files together: it creates the
+status bar item and the tree, registers the commands, starts the watchers and runs the first check. Every action
+runs GithubMaster's own CLI (`ghm`, or `loadout/ghmGHM.py`) through `vscCli.js`.
 
-- `vscCli.js`: finds the GithubMaster command (the setting, `ghm` on the PATH, or `ghmGHM.py`) and runs it.
+Four files never import `vscode`, so the unit tests load them directly: `vscCli.js`, `vscData.js`, `vscText.js`,
+`vscUsageView.js`. The rest need VS Code, or the test stub.
+
+- `vscCli.js`: finds the GithubMaster command (the `githubmaster.command` setting, `ghm` on the PATH, then
+  `loadout/ghmGHM.py` under `GHM_HOME` or `~/.githubmaster/home`) and runs `ghm api …` (JSON) or text commands.
 - `vscData.js`: turns the JSON from `ghm api` into plain objects, with a default for each missing key.
-- `vscText.js`: shell quoting, the one-line installer for each system, the status bar words, plurals.
+- `vscText.js`: shell quoting and command lines, the one-line installer for each system, the status bar words,
+  plurals and number formatting.
 - `vscUsageView.js`: the HTML for the usage page, with an inline SVG bar chart and no scripts.
-- `vscStatus.js`: checks each workspace folder, keeps the answers, picks the folder in front.
+- `vscStatus.js`: checks each workspace folder with `ghm api status`, keeps the answers, picks the folder in
+  front; also reads the settings, shows the folder picker, and shows the "ghm not found" notice.
-- `vscBar.js`: the status bar item ("GHM ✓", "GHM ✗ 3", "GHM +").
+- `vscBar.js`: the status bar item ("GHM ✓", "GHM ✗ 3", "GHM +", "GHM ?").
 - `vscTree.js`: the GithubMaster tree in the activity bar: Workspace and Stacks.
-- `vscWatch.js`: file watchers, debounce, the timer, and the settings change check.
+- `vscWatch.js`: file watchers, debounce, the timer, and checks when the folders, saved files or settings change.
-- `vscTerminal.js`: runs long commands in an integrated terminal and keeps the output channel.
+- `vscTerminal.js`: runs long commands in an integrated terminal, keeps the output channel, and opens plans in
+  an editor tab.
 - `vscWizard.js`: the Set up workspace wizard, Apply stack, and Show plan.
-- `vscActions.js`: every other command: doctor, install tools, update, uninstall, usage, dashboard, install.
+- `vscActions.js`: registers every command, and runs the ones that are not wizards: doctor, install tools,
+  update, uninstall, usage, dashboard, copy install line, install GithubMaster, set path, refresh, status click.
+
+## How to run
+
+- In VS Code: open `apps/vscode` and start the extension. `package.json` has `"main": "./extension.js"` and
+  activates on `onStartupFinished`.
+- Tests: `npm test` from `apps/vscode`, or `node --test apps/vscode/test` from the repo root.
+
+## What depends on it
+
+- `../extension.js` loads `vscBar`, `vscTree`, `vscActions`, `vscWatch`, `vscStatus` and `vscTerminal`.
+- `../test/unit.test.js` loads `vscCli`, `vscData`, `vscText` and `vscUsageView`.
+- `../package.json` declares the command IDs, the `githubmaster.workspace` view and the settings this code uses.
+- `../.vscodeignore` leaves this README out of the packaged extension.
```

**What changed and why:**
- **vscCli.js:** the old line skipped the `GHM_HOME` step and the `~/.githubmaster/home` path. The full search order is in `apps/vscode/src/vscCli.js:2-3` and `:68-69`.
- **vscBar.js:** the old line was missing the "GHM ?" state. See `apps/vscode/src/vscBar.js:2` and `apps/vscode/src/vscText.js:67`.
- **vscStatus.js:** the old line skipped the settings reader, the folder picker and the not-found notice. See `apps/vscode/src/vscStatus.js:2-3`, `:15`, `:63` and `:79`.
- **vscTerminal.js:** the old line skipped opening plans in an editor tab. See `apps/vscode/src/vscTerminal.js:2` and `:27`.
- **vscActions.js:** it registers *every* command, wizards included (`apps/vscode/src/vscActions.js:218-237`). The old line also left out copy install line, set path, refresh and status click.
- **vscWatch.js:** the old line skipped folder changes and file saves (`apps/vscode/src/vscWatch.js:57-63`).
- **vscText.js:** the old line skipped command lines, joining steps and number formatting (`apps/vscode/src/vscText.js:22`, `:33` and `:47`).
- **No `vscode` import:** I checked the `require` lines at `vscCli.js:5-8`, `vscData.js:3`, `vscText.js` (none at all) and `vscUsageView.js:4`.
- **How to run:**
  - `main` and activation come from `apps/vscode/package.json:25-28`.
  - The test command comes from `apps/vscode/package.json:214` and `apps/vscode/test/README.md:3-4`.
  - I didn't find a launch config for "start the extension" (a `.vscode/` folder is listed at `apps/vscode/.vscodeignore:1`). Whether it exists is **NOT CHECKED**.
- **Depends on it:**
  - `apps/vscode/extension.js:5-10`
  - `apps/vscode/test/unit.test.js:10-30`
  - `apps/vscode/.vscodeignore:8`
  - `apps/vscode/package.json:52` (view ID) and `:56-142` (command IDs)
  - Other files in the repo that might load these modules: **NOT CHECKED**.
