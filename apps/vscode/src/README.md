# src

The extension's code. `extension.js` (one level up) wires these files together.

- `vscCli.js`: finds the GithubMaster command (the setting, `ghm` on the PATH, or `ghmGHM.py`) and runs it.
- `vscData.js`: turns the JSON from `ghm api` into plain objects, with a default for each missing key.
- `vscText.js`: shell quoting, the one-line installer for each system, the status bar words, plurals.
- `vscUsageView.js`: the HTML for the usage page, with an inline SVG bar chart and no scripts.
- `vscStatus.js`: checks each workspace folder, keeps the answers, picks the folder in front.
- `vscBar.js`: the status bar item ("GHM ✓", "GHM ✗ 3", "GHM +").
- `vscTree.js`: the GithubMaster tree in the activity bar: Workspace and Stacks.
- `vscWatch.js`: file watchers, debounce, the timer, and the settings change check.
- `vscTerminal.js`: runs long commands in an integrated terminal and keeps the output channel.
- `vscWizard.js`: the Set up workspace wizard, Apply stack, and Show plan.
- `vscActions.js`: every other command: doctor, install tools, update, uninstall, usage, dashboard, install.
