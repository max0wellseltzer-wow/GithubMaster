# CONTRACT: what `ghm` promises (the outside of the box)

GithubMaster is big and tangled inside. You do not need the inside to USE it.
This file + the `ghm` command are the whole surface. Using GHM (not changing it)? Read this file only.
Do NOT open `loadout/` or `workshop/` to use GHM. Open them only to CHANGE GHM.

Proof: `python -B workshop/bench/surfaceGHM.py` runs every row marked with a case in a throwaway sandbox and checks
the output word for word against `workshop/bench/surface/<case>.txt`. If it prints `SURFACE HOLDS`, this file is true.
Inside may be rewritten freely; while the surface holds, nothing a user sees broke.

Words: `<ws>` = a workspace folder (a folder Claude sessions work in). Stack = a named list of pieces
(`ghm api stacks` lists them). Exit 0 = worked, 1 = refused or found faults.

## Read-only: changes nothing

| Command | You give | You get | Exit | Case |
|---|---|---|---|---|
| `ghm where` | nothing | the folder GHM runs from | 0 | 01-where |
| `ghm version` | nothing | `githubmaster <version>` | 0 | 02-version |
| `ghm list` | nothing | one line per tracked workspace: `ok <path>`; none: `no workspace tracked yet: ghm init` | 0 | 03, 12 |
| `ghm plan <ws> <stack>` | folder, stack | numbered pieces with one line each, ends `PLAN ONLY: nothing was installed` | 0 | 06-plan-lean |
| `ghm doctor [<ws>...]` | folders (default: here) | per folder `alive` or `N faults` + one line per fault; ends `ALIVE: 0 faults` or `NOT ALIVE: N faults` | 0 alive, 1 faults | 07, 11, 15 |
| `ghm usage <ws> [--week]` | folder | what its sessions spent; none: `No Claude Code transcripts found ...` | 0 | 08-usage-none |
| `ghm pulse [<ws>]` | folder | where the last session leaked usage vs the norm; none: `no session transcript` | 0 | 09-pulse-none |
| `ghm clinic [<ws>] [--only a,b]` | folder | one line per clinician (`clear` or findings under it) | 0 | not pinned (list of clinicians grows) |
| `ghm chain list` / `show <name>` | nothing / name | each button: `[name] Label`, then its steps | 0 | 04-chain-list |
| `ghm chain run <name> <ws>\|--all` | button, folder | each step's own output, in order (the step may write) | 0 | not pinned |
| `ghm compile "<label>: a, then b"` | one sentence | the button it makes; ends `not saved: add --save to keep it` | 0 | 05-compile |
| `ghm uninstall <ws>` (no `--yes`) | folder | each file it WOULD delete/edit; ends `WOULD DO the above. Nothing was changed` | 0 | 13-uninstall-show |
| `ghm api <name>` | status, stacks, presets, pieces, programs, plan, usage, chains | one JSON document | 0 | not pinned (lists grow) |
| `ghm preset list` | nothing | one line per preset | 0 | not pinned (list grows) |

## Writes: changes files

| Command | You give | You get | Writes | Exit | Case |
|---|---|---|---|---|---|
| `ghm apply <ws> [<stack>]` | folder, stack (default: its recorded one) | the plan, then each piece installed; ends `STACK OK <stack>` | pieces into `<ws>/.claude/`, `<ws>/config/stack.txt`; tracks `<ws>` | 0 | 10-apply-lean |
| `ghm uninstall <ws> --yes` | folder | same list as without `--yes`; ends `UNINSTALLED ... saved in <backup>.zip` | removes only what GHM wrote; changed files kept and named; zip in `~/.githubmaster/backups/` | 0 | 14-uninstall-yes |
| `ghm new <seed\|prototype\|project> <dir> --purpose "<sentence>"` | kind, new folder, purpose | `seeded N files`, guard checks, then `SEEDED <dir> (nothing committed, nothing pushed)` and what to read first | a new folder; tracks it | 0 | 16-new-seed |
| `ghm compile "..." --save` | sentence | the button, then `saved` | `~/.githubmaster/chains.txt` | 0 | not pinned |
| `ghm chain save\|delete\|on\|off ...` | button name (+ folder for on/off) | done line | `~/.githubmaster/chains.txt`; on/off edit the workspace start hook | 0 | not pinned |
| `ghm owner <name>` | a name | done line | `~/.claude/ghm-owner.txt` | 0 | not pinned |
| `ghm track <ws>` / `untrack <ws>` | folder | done line | `~/.githubmaster/workspaces.txt` | 0 | not pinned |
| `ghm preset apply ...` | preset, folder | like apply | like apply | 0 | not pinned |

## Not tested here (network, interactive, system-wide, or slow)

| Command | Why not pinned |
|---|---|
| `ghm init` | asks questions |
| `ghm update` | network (pulls GHM), then applies to every tracked workspace |
| `ghm ready [--install-tools]` | installs programs on the PC |
| `ghm serve [--lan]` | stays running (dashboard server) |
| `ghm setup`, `ghm shell-integration install\|remove`, `ghm uninstall --self` | change the PC itself |
| `ghm console` | interactive prompt |
| `ghm spell` | writes the word-math dictionary |
| `ghm run bench\|lab\|flow` | slow; clone only |

Where GHM keeps its own data: `~/.githubmaster` (`$GHM_DATA` moves it). Where it lives: `ghm where` (`$GHM_HOME` moves it).

## Changing the surface on purpose

1. Change the code.
2. `python -B workshop/bench/surfaceGHM.py` shows the diff.
3. If the new output is what you meant: `python -B workshop/bench/surfaceGHM.py update <case>`.
4. Update the row in this file.
5. New command worth pinning: add a line to `workshop/bench/surface/cases.txt`, run `update <case>`.
