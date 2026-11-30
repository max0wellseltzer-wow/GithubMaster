# apps/

GithubMaster outside a terminal. Every app here runs the same `ghm` command (`loadout/ghmGHM.py`); none does
GithubMaster's work itself, so each one stays thin. Install `ghm` first (`install/README.md`).

| Folder | What it is | Where it runs | Start it |
|---|---|---|---|
| `claude-plugin/` | slash commands, a skill and a start check inside Claude Code | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install githubmaster@githubmaster` |
| `caveman-plugin/` | Claude's reply style for Max (short, with full steps when he must act); does not run `ghm` | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install caveman@githubmaster` |
| `../loadout/plugins/ghm-lean/` | GithubMaster's savers and orbit checks as hooks in any repo, 0 tokens of model context; built by `loadout/plugins/pluginGHM.py build`, runs the pieces' own files | Claude Code, every system | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install ghm-lean@githubmaster` |
| `ui/` | the dashboard: workspaces' health, stack builder, usage charts, programs. A web app that installs on a phone (PWA) | a browser, a phone on the same Wi-Fi, and inside the desktop app | `ghm serve` (add `--lan` for a phone) |
| `desktop/` | the desktop app (Tauri): tray icon, a notice when a workspace breaks or a session spends too much, scheduled doctor, keys in the system keychain, auto-update | Windows, macOS, Linux | `cd apps/desktop`, `npm install`, `npm run dev` |
| `vscode/` | the VS Code extension: status bar, workspace tree, doctor on save, init wizard, usage view | VS Code, every system | `cd apps/vscode`, `npm ci`, `npm test`, `npx @vscode/vsce package` |
| `README.md` | this page | | |

Each folder's own `README.md` says how to build, test and release it. A tagged release (`v*`) builds all of them:
`.github/workflows/release.yml`.
