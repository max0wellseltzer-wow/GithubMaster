I couldn't list the folder, so I found the files by name: I opened the nine names the parent README's command table points to (`apps/claude-plugin/README.md:17-27`) and all nine exist. There may be other files I didn't find (NOT CHECKED). There is no `README.md` in this folder, so here is a full one rather than a diff.

```markdown
# commands/

The slash commands of the `githubmaster` Claude Code plugin. Each `.md` file here is one command,
called `/githubmaster:<file name>`. The top of each file gives its `description`, an `argument-hint` when it
takes arguments, and the `allowed-tools` it may run. The text below that is what Claude follows.
Every command runs the `ghm` command. None of them carries GithubMaster itself.

## Files

| File | Command | What it is for |
|---|---|---|
| `install.md` | `/githubmaster:install` | Shows the one-line installer for your system and runs it after you say yes. On Windows it asks you to paste it into PowerShell. May run only `curl`, `sh`, `uname`. |
| `init.md` | `/githubmaster:init [folder]` | Asks about the folder one question at a time (kind, purpose, stack, tools), then runs `ghm init … --yes` and `ghm doctor`. |
| `doctor.md` | `/githubmaster:doctor [folder]` | Runs `ghm doctor` and explains "alive" or each fault with its fix. Asks before fixing anything. |
| `apply.md` | `/githubmaster:apply [stack]` | Runs `ghm plan . <stack>`, asks which pieces to leave out, then runs `ghm apply . <stack> [--without …]` and `ghm doctor .`. With no stack it brings the folder up to date. |
| `ready.md` | `/githubmaster:ready` | Lists missing programs from `ghm api programs .`, then runs `ghm ready . --install-tools` after you say yes. |
| `usage.md` | `/githubmaster:usage [--week]` | Runs `ghm usage .` and sums up the spend in 3–5 lines. |
| `update.md` | `/githubmaster:update` | Runs `ghm list`, then `ghm update` after you say yes. Reports one line per workspace. |
| `uninstall.md` | `/githubmaster:uninstall` | Runs `ghm uninstall .` (shows only), then `ghm uninstall . --yes` after a clear yes. |
| `dashboard.md` | `/githubmaster:dashboard [--lan]` | Tells you to run `ghm serve [--lan]` in your own terminal, because it keeps running until stopped. |

## How to run

1. In Claude Code: `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then
   `/plugin install githubmaster@githubmaster`, then restart.
2. Type `/githubmaster:` to see the commands.
3. If `ghm` is missing, run `/githubmaster:install` first.

Every command except `install` is allowed only `Bash(ghm:*)`.

## What depends on this folder

- `../README.md` has the command table that lists these files. Keep it in step when you add or rename one.
- `../.claude-plugin/plugin.json`: its `description` names these commands.
- `/.claude-plugin/marketplace.json`: the `githubmaster` entry (source `./apps/claude-plugin`) lists
  `/githubmaster:init, :doctor, :apply, :ready, :usage, :update, :uninstall, :dashboard, :install`.
- `../skills/githubmaster/SKILL.md` sends the user to `/githubmaster:install` when `ghm` is missing.
- `../hooks/hooks.json`: the start-of-session check also points to `/githubmaster:install`.
- The `ghm` subcommands these files call: `api stacks`, `api programs`, `init`, `doctor`, `plan`, `apply`,
  `ready`, `usage`, `list`, `update`, `uninstall`, `serve`. A change to their flags breaks these files.
```

## Where each claim comes from

- **Files and commands:** the descriptions, hints and allowed tools come from the top of each file: `commands/install.md:2-3`, `init.md:2-4`, `doctor.md:2-4`, `apply.md:2-4`, `ready.md:2-3`, `usage.md:2-4`, `update.md:2-3`, `uninstall.md:2-3`, `dashboard.md:2-4`.
- **What each command does:**
  - install: `install.md:6-13`
  - init: `init.md:8-20`
  - doctor: `doctor.md:6-10`
  - apply: `apply.md:8-11`
  - ready: `ready.md:5-7`
  - usage: `usage.md:6`
  - update: `update.md:5-7`
  - uninstall: `uninstall.md:5-8`
  - dashboard: `dashboard.md:6-8`
- **Install steps:** `apps/claude-plugin/README.md:8-10`.
- **What depends on it:**
  - the parent README: `apps/claude-plugin/README.md:17-27,34`
  - the plugin description: `.claude-plugin/plugin.json:4`
  - the marketplace entry: `.claude-plugin/marketplace.json:12-13`
  - the skill: `skills/githubmaster/SKILL.md:13`
  - the start check: `hooks/hooks.json:10`

## Problems I found

- **`init.md` and the skill disagree on `--kind`.** `init.md:18` allows `existing`, but `SKILL.md:19` lists only `seed|project|prototype`.
- **The parent README's `apply` row leaves out a step.** It says "a stack on this folder, or its update" (`README.md:22`). It doesn't mention the `ghm plan` step or `--without` that `apply.md:8-10` uses.

## Not checked

- Whether `commands/` holds files other than the nine above.
- Whether the `docs_commands.py` check (`marketplace.json:129`) reads these files.
- Whether the `ghm` flags used here (for example `--install-tools` and `--without`) match the current command line.
