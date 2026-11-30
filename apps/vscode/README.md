# GithubMaster

GithubMaster sets up the workspace that Claude Code sessions work in, and tells you when it is not right. It sits
in the status bar and in its own box in the activity bar. Everything it does is a command of the `ghm` program
that GithubMaster ships, so the extension and the terminal always agree.

## What you see

- **Status bar.** `GHM ✓` means the folder in front is healthy. `GHM ✗ 3` means three faults. `GHM +` means
  GithubMaster is not set up in that folder yet; click it to set it up. Click a fault count to see the faults and
  run the doctor.
- **GithubMaster box** (activity bar). Under **Workspace** you see the stacks applied, the faults, and the missing
  programs with the command that installs each one. Under **Stacks** you see every stack with what it is for.
  Right-click a stack to apply it to the workspace; right-click a missing program to install the tools.
- **Checks by themselves.** The extension checks when VS Code starts, when `.claude/settings.json`,
  `.claude/settings.local.json`, `CLAUDE.md` or `config/stack.txt` change, and every few minutes.

## Commands

All of these are in the Command Palette under **GithubMaster**.

| Command | What it does |
|---|---|
| Set up workspace | A short wizard: the kind of workspace, its folder, what it is for, and a stack. Runs in a terminal so you see each step. |
| Apply stack… | Adds a stack's pieces to a workspace. Shows the plan first and asks before it changes anything. |
| Show plan… | Shows what a stack would do, without changing anything. |
| Run doctor | Checks that the pieces work. The full text goes to the GithubMaster output. |
| Install missing tools | Installs the programs the pieces need (rtk, graphify and others). Asks first. |
| Show usage | Tokens per week and per session, with a small bar chart. |
| Update GithubMaster | Updates the installed GithubMaster in a terminal. |
| Uninstall from this workspace | Takes back what GithubMaster put in this folder. Asks first. |
| Open dashboard | Starts `ghm serve` and opens its address in your browser. |
| Copy one-line install command | Copies the installer command for your system. |
| Install GithubMaster | Runs the one-line installer in a terminal, after you confirm. |
| Set path to the ghm command | Opens the setting that says where `ghm` is. |
| Refresh | Checks again now. |

## Requirements

GithubMaster itself: the `ghm` command, or Python 3 with GithubMaster's `loadout/ghmGHM.py`. If neither is found,
the extension says so and offers to install it.

The extension works in VS Code's remote windows, Codespaces and dev containers. Run it on the machine where the
workspace is, so that `ghm` is found there.

## Settings

| Setting | Default | What it does |
|---|---|---|
| `githubmaster.command` | empty | How to run GithubMaster. Empty finds it for you. A string is a program, or a program and its arguments split on spaces. An array is the program, then each argument. Use the array form for a path with spaces. Only set in your own user settings, never by a workspace. |
| `githubmaster.autoCheck` | `true` | Check on startup, when the files above change, and every few minutes. Turn it off to check only with Refresh. |
| `githubmaster.checkIntervalMinutes` | `10` | Minutes between automatic checks, when auto check is on. |

## Trust

Checks only read the workspace. Actions that install, change or remove files (set up, apply, install tools,
uninstall, install GithubMaster) need a trusted folder, and they ask first.

## Files here

- `README.md`: this page, which is also the Marketplace page.
- `package.json`: the extension manifest: commands, menus, settings, and the activity bar box.
- `package-lock.json`: pins the versions of the one dev tool (`@vscode/vsce`).
- `extension.js`: the entry point; starts everything.
- `.gitignore`: keeps `node_modules/` and built `.vsix` files out of git.
- `.vscodeignore`: keeps the tests, the lock file and the folder notes out of the package.
- `src/`: the code, one file per job. See `src/README.md`.
- `media/`: the activity bar icon. See `media/README.md`.
- `test/`: the unit tests, run with `npm test`. See `test/README.md`.

## License

No license file exists in the repository yet, so no license is granted in this file. The `license` field in
`package.json` points here until one is chosen.
