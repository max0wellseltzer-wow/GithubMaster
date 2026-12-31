# apps/

GithubMaster outside a terminal. Every app here runs the same `ghm` command (`loadout/ghmGHM.py`); none does
GithubMaster's work itself, so each one stays thin. Install `ghm` first (`install/README.md`).

| Folder | What it is | Where it runs | Start it |
|---|---|---|---|
| `claude-plugin/` | slash commands, a skill and a start check inside Claude Code | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install githubmaster@githubmaster` |
| `caveman-plugin/` | Claude's reply style for Max (short, with full steps when he must act); does not run `ghm` | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install caveman@githubmaster` |
| `../loadout/plugins/ghm-lean/`, `ghm-guard/`, `ghm-find/`, `ghm-guide/` | GithubMaster's pieces as hooks in any repo (savers and orbit checks; guards; finders; session rhythm), no fixed context cost: a hook adds text only when it has something to say; built by `loadout/plugins/pluginGHM.py build`, runs the pieces' own files | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install ghm-lean@githubmaster` (or ghm-guard, ghm-find, ghm-guide) |
| `ui/` | the dashboard: workspaces' health, buttons that run chains of commands, stack builder, usage charts, programs. A web app that installs on a phone (PWA) | a browser, a phone on the same Wi-Fi, and inside the desktop app | `ghm serve` (add `--lan` for a phone) |
| `desktop/` | the desktop app (Tauri): tray icon, a notice when a workspace breaks or a session spends too much, scheduled doctor, keys in the system keychain, auto-update | Windows, macOS, Linux | `cd apps/desktop`, `npm install`, `npm run dev` |
| `vscode/` | the VS Code extension: status bar, workspace tree, doctor on save, init wizard, usage view | VS Code, every system | `cd apps/vscode`, `npm ci`, `npm test`, `npx @vscode/vsce package` |
| `workbench/` | hunt for problems, change a part in a safe copy and test it, run experiments, on GithubMaster or any git repo; uses no Claude | a browser on this PC | `ghm workbench`, or double-click `apps/workbench/Workbench.cmd` |
| `modular/` | the pieces as a modular synth to play with, and `rack.py`, which runs a rack built there on real work | a browser (the page), any terminal with Python (`rack.py`) | `python3 apps/modular/rack.py --help` |
| `clack/` | a marble run for thoughts, for Claude to play; it does not run `ghm` and does no work | Claude Code, every system | `python -B apps/clack/clack.py` |
| `README.md` | this page | | |

Each folder's own `README.md` says how to build, test and release it. A release is made on a machine, not on GitHub
(GitHub Actions runs nothing): `python -B workshop/build/releaseGHM.py make vX.Y.Z`, with the desktop installers
built on each system first and passed with `--add` (`desktop/README.md`).
