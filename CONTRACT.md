# CONTRACT: what `ghm` promises (the outside of the box)

GithubMaster is big and tangled inside. You do not need the inside to USE it.
This file + the `ghm` command are the whole surface. Using GHM (not changing it)? Read this file only.
From any folder, `ghm contract` prints it.
One question, not the whole page: `ghm "<what you want, in your own words>"` names the command or the piece for it.
Do NOT open `loadout/` or `workshop/` to use GHM. Open them only to CHANGE GHM.

Proof: `python -B workshop/bench/surfaceGHM.py` runs every row marked with a case in a throwaway sandbox and checks
the output word for word against `workshop/bench/surface/<case>.txt`. If it prints `SURFACE HOLDS`, this file is true.
Inside may be rewritten freely; while the surface holds, nothing a user sees broke.

Words: `<ws>` = a workspace folder (a folder Claude sessions work in). Stack = a named list of pieces
(`ghm api stacks` lists them). Exit 0 = worked, 1 = refused or found faults.

## Read-only: changes nothing

| Command | You give | You get | Exit | Case |
|---|---|---|---|---|
| `ghm` (nothing after it) | nothing | the workspace you stand in (this folder or the nearest one above with a stack): its stack and preset, then `alive: ...` or `N faults:` with the first five, then `next: <the one command to run>`, then `every command: ghm help` and an example of asking in your own words. A hook switched off on purpose is no fault (a guard is). Not a workspace: `<folder>: not a GHM workspace`, `next: ghm go` | 0, 1 faults | 48-bare-here |
| `ghm help` | nothing | every row of this page, one line each (its command and the start of what you get), by this page's sections; made from this page, so the two cannot disagree | 0 | not pinned (list grows) |
| `ghm help <command>` | a command's words (`fix`, `api here`) | each row of this page whose command starts with them (one word: also each row it is a command of, as `ghm track <ws> / ghm untrack <ws>`), whole: the command, then `you give:`, `you get:`, `writes:`, `exit:`, `case:`, `changes files:` lines | 0, 1 no such command (`REFUSED: ...`, then every command: ghm help) | 55-help-command |
| `ghm "<what you want>"` | plain words, quoted | `heard: ...`, up to three commands and three pieces that answer them, `to install the first: ...`, and `next: <a command that changes nothing>` when a command fits best. Nothing it names is run. When word search is unsure, a person's question of two words or more is put to Haiku (one small Claude call, 20 s at most; the first line then says so); switched off, not signed in, or asked from a Claude session: words alone. Unquoted words that start with no command, and `ghm help <two words or more>`, get the same; one mistyped command gets `did you mean: ...`; a sentence that starts with a command's word (`ghm update the docs`) runs nothing | 0, 1 nothing sounds like it, or unquoted (then also `REFUSED: ...`) | 60-heard, 61-heard-typo, 62-sentence |
| `ghm haiku` | nothing | `haiku is on: ...` or `haiku is off: ...`; then, when the chorus.five hooks asked Haiku today, `by itself today: N calls (...), $...` | 0 | 63-haiku |
| `ghm --json <command...>` | any command that ends (not `serve`, `mcp`, `console`, `shell-integration`) | that command run as it is (it writes what it writes), answered as one JSON: `command`, `exit`, `ok`, `answer` (clear, found, unsure or broke, for a command that loadout/baton/stations.txt knows how to read; else null), `verdict` (the line that says it; else the last line that is no next: hint), `lines`, `errors` (stderr), `next` (the command its last next: line names), `contract` (the rows of its word), and `data` when it printed JSON itself. Nothing is asked: stdin is closed | the command's own | 56-json-wrap, 59-json-unsure |
| `ghm <command> ... --json` | any command | one JSON document. Its own where it has one (api, tune, fit, sync, context show or rent, chain run; bare ghm is api here, help and contract are api commands, version and where give one key); every other: the command run alone (no stdin), its output whole: the same envelope as `ghm --json`: `command`, `exit`, `ok`, `answer`, `verdict`, `lines`, `errors`, `next` (the command its last next: line names), `contract` (the rows of its word). serve, mcp, console and shell-integration: an error and a usage | 0 or the command's own; 1 refused | 57-doctor-json |
| `ghm where` | nothing | the folder GHM runs from | 0 | 01-where |
| `ghm version` | nothing | `githubmaster <version>` | 0 | 02-version |
| `ghm contract` | nothing | this page, from any folder (the label of the box) | 0 | 30-contract |
| `ghm brief` | nothing | the brief to fill in before a task: /clear, effort, then Goal, Done when, Where, Don't, Then, Stuck | 0 | 31-brief |
| `ghm list` | nothing | one line per tracked workspace: `ok <path>`; none: `no workspace tracked yet: ghm init` | 0 | 03-list-empty, 12-list-tracked, 19-list-untracked |
| `ghm plan <ws> <stack>` | folder, stack | numbered pieces with one line each, the floor pieces last (`breath.ladder`, `doctor.base`, marked `floor: under every stack`), ends `PLAN ONLY: nothing was installed`; with `--measured`, then the stack's bench row from STACKS.md | 0 | 06-plan-stack |
| `ghm doctor [<ws>...]` | folders (default: here) | per folder `alive` or `N faults` + one line per fault; ends `ALIVE: 0 faults` or `NOT ALIVE: N faults`, then `next: <command>` when there are faults; hooks switched off on purpose are one `resting` line, no fault | 0 alive, 1 faults | 07-doctor-bare, 11-doctor-applied, 15-doctor-removed |
| `ghm fix [<ws>] --plan` | folder (default: here) | each fault, and under it `fix does: <command>` or `yours: <command or act>` (in a workspace with a preset and no stack, `ghm apply` reads `ghm preset apply <preset> <ws>`); ends `PLAN ONLY: nothing was changed`; no fault: `NOTHING TO FIX` | 0 | 50-fix-plan |
| `ghm go [<folder>] --plan` | folder (default: here) | `<folder>: fits`, one line per stack that fits with its reason, the plan of `ghm apply`, then `to do it: ghm go ...` | 0 | not pinned (the plan lists this PC's programs) |
| `ghm usage <ws> [--week]` | folder | what its sessions spent; none: `No Claude Code transcripts found ...` | 0 | 08-usage-none |
| `ghm pulse [<ws>]` | folder | where the last session leaked usage vs the norm; none: `no session transcript` | 0 | 09-pulse-none |
| `ghm fleet census <owner/repo>`, `fleet collisions <base> <branch>...`, `fleet leaks [<ws>]` | repo, branches or folder | census: one line per open PR against the repo's default branch (`--base` overrides) (DONE, ONE MORE PASS, LIVE or STALE; a PR that conflicts with the base is STALE whatever its age; needs GitHub, so no surface case pins it) and a scoreboard with moves since the last census; collisions: `CONFLICT:` lines (each branch with the base, each pair, by `git merge-tree`), files 2+ branches touched and their selftests run on the merged result in a temporary worktree (the checkout is not touched); leaks: caches in template folders, else `leaks: none in template folders` | 0, 1 found something, 2 usage | 45-fleet |
| `ghm context [show <ws>]` | folder (default: here) | every hook of the workspace as a slot: event, mode (on, quiet, off), cap, tokens it added and kept last run, ms; then the settings levers and what has no switch; none: `no switchboard here: ...` | 0, 1 none | 33-context-none |
| `ghm context rent [<transcript>\|<sid>]` | session (default: the newest) | what the context holds by source (hooks, tool results, prompts, CLAUDE.md), tokens and rent (tokens x turns re-read) | 0 | |
| `ghm cpu` | nothing | the machine (cores, free memory, heavy places taken), then each Claude session here that has the piece run.cpu: running, idle or waiting for you, its context, folder, heavy command and files being edited; then who is in line; ends `N sessions here` | 0 | not pinned (says what this PC runs) |
| `ghm cpu <words or files>` | words | the running sessions that edited files of those names, most first, each with its `ghm cpu tell` line, or `no running session edited such a file: start a fresh one` | 0 | 60-cpu-place-none |
| `ghm cpu map [<ws>]` | folder (default: here) | one line per group of pieces (guards, checks, find, limit...): those with a hook on in that folder, or `nothing on` | 0 | 59-cpu-map |
| `ghm cpu score` | nothing | what run.cpu refused here by kind, how many refusals over a file or git proved right or needless, its processor time per hook; ends `TOO EARLY`, `IDLE`, `TOO FEW TO SAY`, `TOO CAUTIOUS` or `EARNS ITS PLACE` and why | 0 | not pinned (says what happened on this PC) |
| `ghm clinic [<ws>] [--only a,b]` | folder | one line per clinician (`clear`, `findings`, `unread` (it had nothing to look at) or `broke`, then its plain name in brackets; what it found under it); ends `CLINIC CLEAR`, `CLINIC FOUND SOMETHING` or `CLINIC A CLINICIAN BROKE` | 0 clear, 1 findings or `REFUSED:` (an unknown clinician, no such folder), 2 a clinician broke | not pinned (list of clinicians grows) |
| `ghm chain list` | nothing | each button: `[name] Label`, then its steps | 0 | 04-chain-list |
| `ghm chain show <name>` | button | the button as one sentence, to paste into `ghm compile` on another PC; unknown name: `REFUSED: no button named ...` | 0, 1 unknown | 25-chain-show, 29-chain-gone |
| `ghm chain run <name> <ws>\|--all` | button, folder | each step's own output, in order (the step may write) | 0 | not pinned |
| `ghm compile "<label>: a, then b"` | one sentence | the button it makes; ends `not saved: add --save to keep it` | 0 | 05-compile |
| `ghm uninstall <ws>` (no `--yes`) | folder | each file it WOULD delete/edit; ends `WOULD DO the above. Nothing was changed` | 0 | 13-uninstall-show |
| `ghm api here [<ws>]` | folder (default: here) | bare `ghm` as one JSON: `path`, `workspace`, `stacks`, `preset`, `alive`, `faults` (each: `line`, `kind`, `fix_does_it`, `remedy`), `missing_programs`, `next` (the one command to run now; empty when nothing is wrong), `next_why` | 0 | 52-api-here |
| `ghm api commands` | nothing | every row of this page as JSON: `command`, `you give`, `you get`, `writes`, `exit`, `case`, `changes_files`, `pinned` | 0 | not pinned (list grows) |
| `ghm tune [<ws>] [--json]` | folder (default: here) | the workspace's newest session: its hook events ranked by rent (tokens x the turns that re-read them), under each the slots that print on it (mode, tokens kept last run, `worth:` what the bench measured its piece is worth: `SIMPLIFY`, `KEEP`, `MORE RUNS`, `UNMEASURED` or `NOT A PIECE`), then what each unmeasured piece `needs` (the bench run that would decide), the `threshold:` (a slot is proposed off only when its piece's leave-one-out arms read `SIMPLIFY`), `proposed:` and the switch commands; ends `PROPOSAL only: nothing was changed. ...`; no transcript: `no session transcript with hook output to rank: ...`. `--json`: `path`, `turns`, `switchboard`, `events`, `threshold`, `proposals`, `worth` | 0 | 54-tune (no transcript) |
| `ghm baton list`, `ghm baton check` | nothing | the lines, name and what each is for; check: every line can be walked to an end, ends `BATON OK (N lines, N stations)` | 0, 1 when check finds a fault | 57-baton-list, 58-baton-check |
| `ghm do "<what you want to know>"` | plain words, in a workspace with the stack `moments` | the answer of the one sleeping tool those words ask for, or its command when it needs a name filled in; none fits: `No tool answers exactly that. Nearest:` and five; no such workspace: `REFUSED: no sleeping pieces here ...` | 0, 1 none | 58-do-none |
| `ghm moments [<words>]` | in such a workspace | one line a piece: `on`, `off` or `other` (another hook here runs it), its name, the moment it wakes at, what it does, how often it spoke here, and on this computer how often Claude acted on it; same refusal | 0, 1 none | 59-moments-none |
| `ghm agents [<ws>]` | folder (default: here) | the workspace's deny rules, ask rules and checks as one block for `AGENTS.md`, for agents that do not read `.claude/` (Codex, Cursor, Gemini). Ends with the git hooks that refuse a commit or push for every agent (`Enforced for every agent`), when the repo has any. It prints; the owner pastes | 0 | 53-agents |
| `ghm clinic --names` | nothing | one line per clinician: its plain name, its name, what it checks. `--only` takes either name | 0 | not pinned (list grows) |
| `ghm api <name>` | here, commands, status, stacks, presets, pieces, programs, plan, usage, chains | one JSON document and nothing else; given wrong (unknown name, missing or bad args, `--help`): `{"error": what is wrong, "usage": how to call it}` | 0, 1 given wrong | not pinned (lists grow) |
| `ghm api plan` (no repo or stack) | nothing | only `{"error", "usage"}`, no argparse text | 1 | 32-api-plan-bare |
| `ghm api nosuch` (a name not in the list) | nothing | one `{"error", "usage"}` JSON naming the 8 names, no other text | 1 | 33-api-unknown |
| `ghm api` (no name) | nothing | the same one JSON: error and usage list the 8 names (status, stacks, presets, pieces, programs, plan, usage, chains) | 1 | 34-api-names |
| `ghm preset list` | nothing | one line per preset | 0 | not pinned (list grows) |
| `ghm away --help` | nothing | usage of the capped overnight run: task, --repo, --max-usd (dollars or auto), --max-tokens, --max-minutes, --plan-stop, --turns, --model, --price | 0 | 35-away |
| `ghm nightshift` | nothing | usage of the cloud night shift: setup, run, loop, watch, status, schedule (a clone only; the commands need a Claude API key) | 0, 1 an unknown command | 48-nightshift |
| `ghm factory` | nothing | usage of the ticket line: plan, tick, board, add, say, events, each on the repo you are in (issues labelled `factory`; `--hub <folder>` or `FACTORY_HUB` keeps tickets as files, no GitHub). `board` prints one line a job: stage, runs, dollars, what is next | 0, 2 an unknown word | 58-factory |
| `ghm clinic --help` | nothing | usage: folder, --only, --all | 0 | 36-clinic |
| `ghm console <ws>` | folder | the numbered menu and the `ghm>` prompt; ends when input ends | 0 | 37-console |
| `ghm init --help` | nothing | usage: folder, --kind, --purpose, --stack, --owner, --install-tools, --yes (init itself writes, so only the help is pinned) | 0 | 38-init |
| `ghm preset` | nothing | what presets are and the commands to list, show, apply | 0 | 39-preset |
| `ghm ready` | nothing | `ALL READY` when the programs it needs are there (never installs without --install-tools) | 0 | 40-ready |
| `ghm run` | nothing | the workshop's reports, one line each (`arena`, `idle`, `panel`, `lineage` ...), then `ghm run <name> [...]: ...` and `ghm run bench\|lab\|flow: ...` | 0 | 41-run |
| `ghm run nosuch` (a name not in that list) | a word | `REFUSED: ghm run has no 'nosuch'. ...` | 1 | 57-run-unknown |
| `ghm serve --help` | nothing | usage: --port, --lan; no server is started | 0 | 42-serve |
| `ghm shell-integration bogus` | a word that is not install or remove | `REFUSED: ghm shell-integration [install\|remove]` and nothing written | 2 | 43-shell-integ |
| `ghm spell` | nothing | the empty-dictionary line `NO SPELLS YET in ...` | 0 | 44-spell |

`ghm setup` and `ghm update` have no case: both act when given any argument, even `--help` (setup puts home in place, update runs git pull on the clone), so there is no offline form to pin.

## Writes: changes files

| Command | You give | You get | Writes | Exit | Case |
|---|---|---|---|---|---|
| `ghm apply <ws> [<stack>]` | folder, stack (default: its recorded one, the update) | the plan, then each piece installed, the floor pieces last (`--without <name>` leaves one out); ends `STACK OK <stack>`. With `--plan`: the plan only | pieces into `<ws>/.claude/`, `<ws>/config/stack.txt`; tracks `<ws>` | 0 | 10-apply-stack, 21-apply-plan, 22-apply-again, 23-apply-update |
| `ghm fix [<ws>]` | folder (default: here) | `<ws>: N faults, M fixed`, one line per repair, then each fault left with `yours: <command or act>`; ends `FIXED: alive` or `NOT ALIVE: N left, each with its command above`; no fault: `<ws>: alive`, `NOTHING TO FIX` | carried hook copies put back or taken out, twin hooks out of `settings.local.json`, then the recorded stack applied again (as `ghm apply <ws>` does); a workspace with a preset and no stack: its recorded preset applied again (as `ghm preset apply <preset> <ws>` does, `--local` when it was applied so). At every session start the doctor's start hook runs it when a fault is one it mends and a stack or preset is recorded: one line `doctorGHM: ghm fix repaired M of N faults at this start (...)`, nothing when there is nothing to repair, at most 30 s | 0 alive, 1 faults left | 49-fix-alive |
| `ghm go [<folder>]` | folder (default: here) | `<folder>: fits` and its stacks with reasons, the output of apply, then `undo: ghm uninstall ... --yes` and `next: ...`. No question asked. A workspace already: `ghm fix` on it. Not a folder: `REFUSED: ...` | like apply; tracks the folder | 0, 1 refused or not set up | 51-go-again |
| `ghm context adopt\|release [<ws>]`, `ghm context on\|quiet\|off <slot>...`, `cap <slot>... <tokens>`, `budget <event> <tokens>`, `move <slot> <n>`, `lever <key> <value>` | run in the workspace | `adopt`: `switchboard: N slots`; a switch: one line per slot hit; `release`: every hook back as it was | `<ws>/.claude/switchboard.json`, `<ws>/.claude/settings.json` | 0 | |
| `ghm moments off\|on <piece>...` | pieces of the stack `moments` | `off <pieces>` or `on <pieces>`; an unknown name: `REFUSED: ...` | `ghm-moments-off.json` in the workspace's git folder | 0, 1 refused | not pinned |
| `ghm uninstall <ws> --yes` | folder | same list as without `--yes`; ends `UNINSTALLED ... saved in <backup>.zip` | removes only what GHM wrote; changed files kept and named; zip in `~/.githubmaster/backups/` | 0 | 14-uninstall-yes |
| `ghm new <seed\|prototype\|project> <dir> --purpose "<sentence>"` | kind, new folder, purpose | `seeded N files`, guard checks, then `SEEDED <dir> (nothing committed, nothing pushed)` and what to read first | a new folder; tracks it | 0 | 16-new-seed |
| `ghm compile "..." --save` | sentence | the button, then `saved` | `~/.githubmaster/chains.txt` | 0 | 24-compile-save |
| `ghm chain on <name> <ws>` | button, folder | the stack re-applied with the start-hook piece added | the workspace's `.claude/` start hook | 0 | 26-chain-on |
| `ghm chain off <name> <ws>` | button, folder | `<name> is no longer run at every session start in <ws>` (the last one off takes the hook out) | the workspace's `.claude/` | 0 | 27-chain-off |
| `ghm chain delete <name>` | button | `deleted <name>` | `~/.githubmaster/chains.txt` | 0 | 28-chain-delete |
| `ghm chain save ...` | button | done line | `~/.githubmaster/chains.txt` | 0 | not pinned |
| `ghm owner <name>` | a name | `On this PC the owner is now called "<name>"` | `~/.claude/ghm-owner.txt` | 0 | 17-owner |
| `ghm haiku on` / `ghm haiku off` | nothing | the line `ghm haiku` then prints | `~/.githubmaster/haiku-off` (off writes it, on removes it) | 0 | not pinned (hearGHM's selftest) |
| `ghm haiku try` | nothing | about 27 real Haiku calls (about a cent), a line each (`ok` or `MISS`, seconds, the answer), then `HAIKU N of M as meant; $... in all, $... a call, ...` | `~/.githubmaster/haiku-calls.tsv` | 0, 1 Haiku does not answer (`REFUSED: ...`) | not pinned (it costs money) |
| `ghm track <ws>` / `ghm untrack <ws>` | folder | `tracked <ws>` / `untracked <ws>` | `~/.githubmaster/workspaces.txt` | 0 | 20-track, 18-untrack |
| `ghm play [--keep <dir>] <command> ...` | any ghm command (`{ws}` in an argument is the sandbox workspace; TMPDIR/TMP/TEMP point at the sandbox's `tmp/`); none: makes the folder and prints the `export` lines | the command's own output, then `created:`/`changed:`/`removed:` lines (paths inside the play folder) and `NOTHING LEAKED`, or `LEAKED: <path>` (the real `~/.githubmaster`, `~/.claude/ghm-*` or the clone changed, or a file new in the system temp folder during the run, tempfile-style random names left out; a program running alongside can cause one) / `IGNORED GHM_DATA: <path>` (a tool wrote `~/.githubmaster` instead of `GHM_DATA`) | only a throwaway folder (temp, deleted after; `--keep` keeps it) | 0, the command's own code, 1 leaked | 34-play-owner, 35-play-bare |
| `ghm almanac [--json] [--repo <folder>]` | a git folder (default the clone) | busiest day and hour, streaks, hot files from its git history (which changes with every commit); `GithubMaster almanac: no commits yet.` for a folder with none, `cannot tell` for a copy with only recent history | nothing (a parse cache in the git dir) | 0 | 46-almanac-empty |
| `ghm fortune [--seed N\|--today]` | none | one lesson from the repo's own notes, random by design (`--seed` repeats one); a bad flag prints usage | nothing | 0, 2 usage | 47-fortune-bad |
| `ghm latest [<folder>]` | a folder (default: here); network (git fetch) | `GHM OK: ...` or `GHM CHECK: ...` (is GHM the newest, which preset is on, the command to run), then the doctor. Every session start shows the owner the same line through `presets/everywhereGHM.py`; the model never sees it | fast-forwards GHM's clone, only when it is clean, on its default branch and only behind | 0, 1 check or fault, 2 usage | 48-latest-bad |
| `ghm blocked ["<refusal>"\|-\|--paste] [--repo <folder>] [--json]` | a refusal: pasted, on stdin, on the clipboard, or (bare) the newest in the workspace's sessions | its grade (`PROVEN`, `NOT PROVEN.` with guesses, or `UNKNOWN:`), then who, why, do and from for each answer | nothing | 0, 1 when unknown, 2 usage | 48-blocked, 49-blocked-unknown |
| `ghm compare <wsA> <wsB> [--all\|--json]` | two folders, either may be `<folder>@<git rev>` | one row per kind that differs (start text, stack, hooks, permissions, skills, agents, mcp servers, settings), with the names only in A or only in B; ends `DIFFERENT: N kinds differ` or `SAME: a session is handed the same in both`. 3+ folders: per folder what most others have and it lacks (-) and what only it has (+), ends `DRIFT: N of M folders differ from the fleet` or `SAME: the fleet agrees`. `--baseline --brief` with no baseline set: nothing | nothing | 0 same, 1 differ, 2 a folder missing | 48-compare-same, 51-compare-nobase |
| `ghm surface <ws> check` | folder | reruns every command pinned in `<ws>/tests/golden/` (the golden.snap kit's place); ends `SURFACE HOLDS: N pinned commands print what they did` or a diff and `SURFACE CHANGED` | nothing | 0 holds, 1 changed | 49-surface-none |
| `ghm bisect --bogus`, `ghm rhythm --bogus` | a flag it does not know | argparse usage and the error line | nothing | 2 | 53-bisect-bad, 54-rhythm-bad |
| `ghm quarantine` (no command) | nothing | its usage lines | nothing | 2 | 50-quarantine-bare |
| `ghm upstream` (no folder) | nothing | its usage lines | nothing | 2 | 55-upstream-bare |
| `ghm gauntlet` (no folder) | nothing | its usage lines | nothing | 2 | 56-gauntlet-bare |
| `ghm fleet drift <a> <b>` (fewer than 3) | folders | `REFUSED: a fleet is three folders or more ...` | nothing | 2 | 52-fleet-few |
| `ghm preset apply ...` | preset, folder | like apply; in a git repo with uncommitted files, a last line `next       commit what was installed, ...` with the commit command | like apply | 0 | not pinned |

## Not tested here (network, interactive, system-wide, or slow)

| Command | You get | Why not pinned |
|---|---|---|
| `ghm init` | the guide that asks: which folder, what kind, what it is for, which stack; then applies it | asks questions |
| `ghm update` | GHM itself made current, then every tracked workspace brought up to date | network (pulls GHM), then applies to every tracked workspace. On Windows a package update runs in a new window after `ghm` closes (a running program cannot be replaced) |
| `ghm ready [--install-tools]` | the programs the pieces run (rtk, graphify, uv, python...) and which are missing; `--install-tools` installs them | installs programs on the PC |
| `ghm serve [--lan]` | the dashboard (apps/ui) in a browser or on a phone, with its JSON API | stays running (dashboard server) |
| `ghm setup`, `ghm shell-integration install\|remove`, `ghm uninstall --self` | GHM kept where hooks can find it; "Make GHM workspace" in the file managers; GHM off this PC | change the PC itself |
| `ghm console` | a prompt to stay in: buttons by number, plain phrases, every command here | interactive prompt |
| `ghm baton start <line>\|say\|go\|hand\|take\|recheck` | a job walked by code to the first step that is not code. Ends in `YOURS <step>`, `KEEP <n> files` (a tool wrote them: commit, then `go`), `HAND OVER to <who>` and the JSON a fab0 step is completed with, `BROKE <step>` or `BATON DONE` | runs GHM's own checks, slow by nature; keeps the baton in the checkout's `.git/baton.json`, commits nothing, never calls fab0 and never sends the owner's word |
| `ghm spell '<a-b>=<word>' --meaning "<line>"` | word-math: a word named, bred, shrunk or found in the dictionary | writes the word-math dictionary (`=` without `--meaning` is refused) |
| `ghm run bench\|lab\|flow` | the bench, the lab's trials, or a workflow script linted and dry-run | slow; clone only |
| `ghm run <report> [...]` | that report: arena, idle, panel, lineage and the others `ghm run` lists; starts no session, spends no tokens | clone only; its answer depends on the bench's rows, the pieces and the git history. `notes leave`, `claims claim`, `sheets --out`, `miner --write` and `lineage svg` write the file they name |
| `ghm away "<task>" [--repo <folder>] [--max-usd 500] ...` | a capped headless session on its own branch, ending in a stub | spends money: runs `claude -p` (capped, on its own branch) |
| `ghm cpu tell <session\|all> "<text>"`, `cpu wait [cores\|<thing>\|<file>] [--max S]`, `cpu halt "<why>"`, `cpu go` | a session's first letters, a file, a thing named in the workspace's `config/cpu.txt` (`port 3000: npm run dev\|vite`: one command at a time) | tell: `told N: ...`, read by that session after its next step or at its next prompt; wait: `your turn: ...` or, after S seconds (90), `still taken: ...` (exit 1); halt: every session's edits and commands are refused until go (both `REFUSED` to a session) | acts on running sessions; writes `~/.githubmaster/cpu.json` |
| `ghm fit <repo> [--json]` | the stacks that fit, one reason a line with the measured start bytes, then the apply line | clone only; its answer depends on the repo read (files, tests, CI) |
| `ghm prune [--days N]` | installed pieces that woke and changed nothing, or never spoke, in N days, a PROPOSAL list that retires nothing | clone only; reads this PC's record of wakes, or its transcripts where there is none |
| `ghm law fit\|ask\|price\|bet ...` | `fit` rewrites workshop/bench/laws.txt, `ask` and `price` answer with a range, `bet` writes forecasts.txt | clone only; its answers depend on workshop/bench/usage.txt |
| `ghm sync [--json\|--compare <file>]` | GHM and Deck versions and branches across this PC's clones, read-only | clone only; reads this PC's clones |
| `ghm shelf` | the tested pieces no stack names, RECEIPT first, with the presets that hold each; writes nothing | clone only; reads usage.txt, the stacks and the presets in use |
| `ghm compare <ws> --pr <n>` | the pull request's base and head compared, as `<ws>@<sha>` | network: GitHub (gh) gives the pull request's base and head, git fetches them |
| `ghm compare --set-baseline <ws>` | a baseline: `ghm chain on drift <ws>` then prints one line at each session start when the workspace differs from it | writes `$GHM_DATA/compare-baseline.txt` |
| `ghm bisect <ws> [--fault <words>\|--check <command>]` | FIRST BAD, then what that commit changed for a session | slow (one doctor run per commit tried, in a throwaway worktree); its answer depends on the history |
| `ghm surface <ws> propose [--add]\|add <name> -- <command>\|update <name>` | golden commands proposed, added or updated | runs the repo's own programs; add, update and `propose --add` write `<ws>/tests/golden/` |
| `ghm quarantine <ws> [--keep <dir>] -- <command>` | the command run in a copy of `<ws>`, HOME a throwaway copy of ~/.claude's settings, CLAUDE.md, skills, agents, hooks; ends `QUARANTINED` or `LEAKED`, exit 1 | runs any command |
| `ghm rhythm [<ws>] [--days 30]` | commits and session tokens per 3-hour band, the cheapest and dearest | reads this PC's transcripts and the git history |
| `ghm upstream <ws> [--write] [--all]` | one line per hook copy (`level`, `kept`, `behind N`, `merge`, `upstream`, `unruled`, `no ruling`, `conflict`, `lost base`), then `UPSTREAM <ws>: ...`; exit 0 when every copy is level or kept, 1 otherwise. `--write` writes `.claude/hooks/` and `kept-local.txt`, and takes every file back (`TAKEN BACK`) when a selftest or a hook that worked before does not after | its answer depends on GithubMaster's own git history and on the workspace's hook copies; `--write` runs the workspace's hooks and their selftests, and asks Assay where a checkout is beside GithubMaster |
| `ghm gauntlet <ws>... [--quick] [--only <strain>] [--no-own]`, `ghm gauntlet --list` | lines printed as they come: `copy <ws>: ...` first, `FOUND <strain> <hook>: ...` per finding, `not judged <hook>: ...` for a hook its plain event already fails, `left ...` when hooks left processes running (it ends them), then `GAUNTLET <ws>: HELD: ...` or `N FOUND: ...`; exit 0 held, 1 found. `--list`: the strains and the incident each replays | runs the workspace's hooks (in a copy, HOME a throwaway) and its own `tests/test_gauntlet*.py` and `tests/test_replays*.py` (in the workspace); timings in its lines |
| `ghm away ... --max-usd auto [--turns N] [--model M] [--price]` | the cap is the lawbook's 95% top of cost~turns; `--price` prints it and runs nothing | clone only; spends money like `ghm away` |
| `ghm workbench [<folder>]` | a page in the browser to hunt for problems in a git repo, change a part in a safe copy and test it, and run experiments, with no Claude usage; `ghm workbench dig <folder> --minutes 60` hunts with no page, `ghm workbench forget <folder>` takes its copies away | clone only; stays running (a server for this PC only) |
| `ghm mcp` | the GHM MCP server over stdio: ghm_here (state and the next command, the call to start with), ghm_status, ghm_doctor, ghm_plan, ghm_usage, ghm_pulse, ghm_find_piece, and the read-only door ghm_tool | stays running |

Where GHM keeps its own data: `~/.githubmaster` (`$GHM_DATA` moves it). Where it lives: `ghm where` (`$GHM_HOME` moves it).

## Changing the surface on purpose

1. Change the code.
2. `python -B workshop/bench/surfaceGHM.py` shows the diff.
3. If the new output is what you meant: `python -B workshop/bench/surfaceGHM.py update <case>`.
4. Update the row in this file.
5. New command worth pinning: add a line to `workshop/bench/surface/cases.txt`, run `update <case>`.
6. Edited this page? Case 30-contract prints it whole, so run `python -B workshop/bench/surfaceGHM.py update 30-contract`.
7. Output that differs on Windows by design (not by accident): save it as `surface/<case>.windows.txt`; Windows uses it, every other OS uses `<case>.txt`.
