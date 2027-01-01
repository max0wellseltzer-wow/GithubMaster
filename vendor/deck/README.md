# Deck

The control panel for all work and every session: Max uses it by window, browser or terminal; Claude sessions (and
any LLM) use the same panel through hooks, the `deck` command or its MCP tools. One state, one set of rules for both.

**Start here:** type `deck`. It shows one screen: eight jobs, the two commands for each, and `deck help JOB` for
the rest of that job (`deck help` lists every command). The same map (`deck/base/jobs.py`) decides which tools a model sees.

A program on your computer: one command deck for Max and every Claude session, desktop and cloud. Your computer does the bookkeeping, so the
model doesn't have to. Standard-library Python 3.11+; C++ and Rust through your own compilers.

| It replaces | With |
|---|---|
| sessions reading many files to learn "where are we" | `deck brief`: about 8 lines, given to each session at start by a hook |
| pasting command after command into a terminal | **strings**: named command lists, one button or `deck run NAME` |
| sessions wandering, two sessions on two things | **focus**: ONE active task per project; off-track sessions are put **on hold** |
| Claude memory, reading other sessions | notes + log in Deck (`deck note`, `deck recall`), the same for every session, ranked by what sessions actually used |
| long tool output in context | one line per step; the full log goes to a file |

## The control panel

| | Max (human) | A Claude session / any LLM |
|---|---|---|
| See everything | **Board** tab, the dashboard, or `deck board` | `deck board --json` or tool `deck_board` |
| Where am I | the brief on top of the window | brief injected at session start; `deck brief`, `deck_brief` |
| Work the steps | **▶ Next step** (runs the step's string, ticks it on success) | `deck next [--go]`, `deck_next`, `deck_step_done` |
| Workflows | pick a **flow** when adding a task | `deck task add TITLE --flow NAME`, `deck_task_add` |
| Pass the baton | **Handoff…** | `deck handoff TEXT`, `deck_handoff`: the next session's brief starts with it |
| Organize sessions | Sessions tab: Name, Hold, Wake, Forget, Resume | `deck name SID LABEL`, `deck sessions`, `deck_claim` |
| Decide | Start, Focus, Wake, Approve, Drop | any session or Max |
| Momentum | `deck momentum`, the MOMENTUM row on the board | `deck_momentum`, a line in the brief |
| Automate | `deck trigger new`, `deck trigger on NAME` | `deck_trigger_new` (written off), `deck_trigger_fire` |
| Settings | `deck config KEY VALUE` | `deck_config` (read) |

**Flows** are reusable workflows: one TOML file each in `deck/flows/` (shared) or `~/.deck/flows/` (this PC). A step is
text, or `{ text = "...", run = "STRING" }` so **Next** runs that string. See `deck/work/flows.py` and the three starters
(`feature`, `bugfix`, `session-review`).
`deck flow tune NAME` reads the done tasks made from a flow: a flow step left open in at least half of them is marked
DROP, a step sessions added (same words) in at least half and at least 2 is marked ADD; nothing is proposed below 3
done tasks (`--min N`). `--apply` writes the result to `DECK_HOME/flows/NAME.toml` (it wins over the shared flow of
that name) and keeps the file it replaces in `DECK_HOME/flows-history/` (`deck/work/flowtune.py`).

**For LLMs.** `deck guide` prints the playbook a model follows (start from the brief, work the next step, log, hand off
before stopping). `deck mcp` is a standard-library MCP server over stdio. It lists 5 everyday tools (brief, recall, note, log, handoff) plus `deck_tool`, the door to
the other ~90 (`deck_tool` alone lists them by job), so a session carries about 1.6 KB of tool text instead of 30 KB;
`deck mcp --full` or `"mcp_tools": "full"` in `DECK_HOME/config.json` lists every tool. `deck install FOLDER` registers it in that
folder's `.mcp.json`, so every Claude Code session there has `deck_*` tools, and copies the **deck skill**
(`deck/skills/deck/SKILL.md`: the loop a model follows) into `.claude/skills/deck`. Other MCP clients:
`{"mcpServers": {"deck": {"command": "python", "args": ["-B", "<your deck folder>/deck/mcprun.py"]}}}` (mcprun.py
works from any folder; `"-m", "deck", "mcp"` only where deck is pip-installed). Read commands take `--json`.

## Deck by itself

Deck starts and acts without being asked, and each part of that is yours to shape.

| | What happens on its own | Shape it |
|---|---|---|
| **Only when asked** | `deck install --tools`: the deck MCP server in every new Claude session and nothing else: no hooks, no status line, no skill, no brief. A session calls a `deck_*` tool only when its task needs one. Replaces what `--everywhere` put in the user settings | `deck install --everywhere` brings the hooks back; `deck uninstall` takes all of it out |
| **Every LLM app** | `deck install --everywhere` also gives Deck to the other LLM apps it finds: Claude Desktop, Cursor, Windsurf, VS Code, Gemini CLI, Codex (a backup of each file is kept) | `deck connect` shows them; `deck connect APP`, `deck disconnect APP`; `deck config connect_clients off` |
| **Every repo, every machine** | `deck boot FOLDER` writes `.claude/deck_boot.py`, hooks, `.mcp.json` and an AGENTS.md section. Commit them: any session in a clone, cloud included, finds Deck (or clones it once), gets a `deck` command and its brief at once. They stand aside where the user settings already run Deck | `DECK_REPO_URL`, `DECK_SRC`; `DECK_REMOTE=OWNER/REPO` shares state with the desktop; `DECK_NO_SHIM=1` writes no `deck` command, and none is written for a Deck under a temp folder (stderr says so, with `python -m deck` in its place); `deck unboot FOLDER` |
| **Automations** | **triggers**: when something happens (a task done, the last step ticked, a red run, a session starting, a handoff, any change, or a custom event you fire) Deck runs a string or deck commands. Shipped: `red-run-log` (on); `auto-advance` and `selftest-on-done` (off) | `deck triggers`, `deck trigger new NAME --on EVENT [--when K=V] [--run S] [--do "start next"]`, `deck trigger on/off/test/fire`, one TOML file each in `deck/triggers/` or `~/.deck/triggers/` |
| **Momentum** | `deck momentum`: done today and this week, the streak, a progress bar for each project and the active task, the nearest win, recent wins. A line of it in the brief, a row on the board, a WIN line when a task is done | `deck momentum --json`, tool `deck_momentum` |
| **Settings** | every setting in one list, with what it does and its default | `deck config`, `deck config KEY VALUE`, `deck config KEY --reset` |

Triggers follow the same rules for Max and a model: a trigger acts as whoever made the change, runs only workflow
commands (never install, remote or config), and a trigger a session writes is OFF until Max turns it on. Chains stop
at depth 3. Actions run in a background process, so no hook or click waits; each firing is a line in
`DECK_HOME/triggers.log` (`deck trigger log`).

## Install as a Claude Code plugin (any machine, cloud sessions too)

    /plugin install deck --marketplace max0wellseltzer-wow/deck

One install gives every session Deck's hooks (`plugin/hooks.json`, command hooks that run `deck/hookrun.py`), its
MCP tools and the deck skill, with nothing written into any settings file. Needs Python 3.11+ on PATH. Where
`deck install` already put Deck's hooks in a settings file, the plugin's hooks step aside, so no event runs twice.

## Install (Windows)

1. Python 3.11+ from python.org, with **Add to PATH** ticked.
2. Get Deck: `git clone https://github.com/max0wellseltzer-wow/deck C:\deck`
3. Double-click `C:\deck\Install-Deck.bat`. It installs the `deck` and `deck-app` commands, turns Deck on for
   **every new Claude session in any folder** (`deck install --everywhere`: hooks in `~/.claude/settings.json`, the
   MCP server in `~/.claude.json`), puts a **Deck** icon on the desktop, and opens the program.

macOS / Linux: `sh install-deck.sh`. A cloud environment: either make the repos you work in boot Deck (`deck boot FOLDER`,
then commit; nothing to set up in the environment), or put `sh deck/install-deck.sh` in its setup script and add the
deck repo to the environment. With `DECK_REMOTE=OWNER/REPO` among the environment's variables, both set up the shared
state too. The live link starts by itself at the
first hook of the first session (turn that off with `"live_autostart": false` in `DECK_HOME/config.json`); its RAM
(slot, sessions, instructions) is kept in `DECK_HOME/live_ram.json`, so a restart loses nothing.

From then on: double-click the **Deck** icon. Its window has tabs for Board, Strings (▶ Run, live output), Tasks (flows, ▶ Next step,
Handoff), Sessions (names, holds), Queue and Notes & Log. It refreshes itself and, with *Run approved queue* ticked, runs strings queued by cloud sessions
once you approve them. The **Board** tab is the whole panel on one page; *Copy for a Claude session* puts the brief and the guide on the clipboard
for a session without hooks. Brain and Forge are found next to deck, in your home folder or at `C:\brain` / `C:\forge`
(or set `DECK_BRAIN` / `DECK_FORGE`).

First setup, in a terminal:

```
deck project add brain --goal "what done looks like"
deck task add "first task" --paths "src/* docs/*" --step "step one" --step "step two"
deck start T1
deck install C:\brain          # only needed without --everywhere: hooks + MCP in that folder; --lean also turns off
                               # auto memory and denies the tools that read other sessions
deck install C:\brain --save   # hooks + GithubMaster's lean-bone session levers (deck/interfaces/save.py): 50 tools denied,
                               # Skeleton output style, its env caps and settings; no deck MCP server or skill there
```

Other ways in: `deck open` (the same in a browser), `deck unshortcut` (remove the icon).

## Desktop and cloud together

State is one JSON file. Shared mode keeps it in GitHub on its own branch, read and written with `gh api`:

```
deck remote set max0wellseltzer-wow/deck      # makes branch deck-state, then syncs
```

Every write sends the version it read, so two machines can't overwrite each other (the loser replays its change on
the newest copy). If this machine and the shared copy both hold work already, `deck remote set` changes nothing and
says so; `deck remote set OWNER/REPO --merge` joins them (every task, note, session and log line of both, and the
rest of what each holds; when both gave out one number, as Q3, yours gets a new one and Deck says which; this
machine's old state.json is kept as `state.before-join-<time>.json`). Offline changes wait and go up at `deck sync`.
A task made offline whose number another machine gave out meanwhile gets a new one there; what was done to it goes with it,
and the sync says so ("T2 (write the invoice) is now T4"). Cloud sessions run `deck remote set` once per
container (or have the environment's setup script do it). A cloud session needs permission to push to `deck-state`.
With a remote set, the app's *Sync* button pulls and pushes at once; otherwise it syncs at most once a minute.

A string marked `where = "desktop"`, run from a cloud session, is **queued** with its arguments: Max presses *run now* or
*approve* on the dashboard, or `deck serve --worker 20` / `deck worker` runs approved items on the PC and writes the result back.

**Projects threads** (claude.ai/code Projects). A cloud thread runs no settings-file hooks: not the repos'
`.claude/settings.json` and not their `.mcp.json` ([Projects docs](https://code.claude.com/docs/en/claude-projects.md)),
and on 2026-12-07 the `~/.claude/settings.json` hooks a setup script's `deck install --everywhere` wrote did not run
either. It does read each repo's `CLAUDE.md`, so the `deck` command, the deck skill and the CLAUDE.md Deck block
work there. `deck brief` then ends with a `HOOKS: none` line. The documented way to get hooks into cloud sessions is a
plugin on your claude.ai account: claude.ai/customize/plugins > Add > Add marketplace `max0wellseltzer-wow/deck`, then
add deck ([install docs](https://code.claude.com/docs/en/plugins/install.md), Cloud session tab). Not yet tried in a
thread. In a thread the plugin's hooks never step aside for settings-file hooks, because those don't run there.
Without the plugin: in a cloud container, `deck install --everywhere` (the setup script) also writes Deck's hooks
into the deck skill's frontmatter. A thread loads that skill, and a skill's hooks run from the moment it is invoked
until `/clear` ([hooks docs](https://code.claude.com/docs/en/hooks.md), "Hooks in skills and agents"). So the brief
says *invoke the deck skill once* until they run. They run only in a thread, and step aside when the plugin is synced.
Tried in a thread on 2026-12-07: after the skill was invoked, its PostToolUse hook replaced Bash output (the bank
fault PR 99 fixes) and added frames and receipts context, and `deck brief` dropped its HOOKS line.

**Artifacts and Claude Docs.** Deck can't call them, but its PostToolUse hook sees every call a session makes to an
artifact or docs server's publishing tool. `deck published [WORDS]` lists what was published, newest first, with
links, so a later session finds the page instead of making a second one.

**Ultracode and workflows** ([docs](https://code.claude.com/docs/en/workflows.md)). A workflow's agents are subagents,
and settings and plugin hooks run in subagents, with `agent_id` and `agent_type` added to the input
([hooks docs](https://code.claude.com/docs/en/hooks.md)). The workflow runs in the background, so the main agent can
Stop while it works. Claude Code's Stop input then lists it in `background_tasks`. Deck reads that Stop as *paused,
not done*: the session keeps its slot, so its agents keep editing, and no rebirth or handoff is asked. The first Stop
with nothing running ends the turn as before. `deck lib` lists saved workflows (`.claude/workflows/*.js`, a plugin's
`workflows/`) by the `/name` they run as.

## More than one person

`deck people add max owner`, then `deck people add ana member` (or `viewer`). Who is at a terminal: `DECK_USER`, or
`"me"` in `DECK_HOME/config.json` (default `max`); `deck whoami`. Roles are in the shared state, so every machine
agrees. Owners have Max's switches (undo, andon clear, protect, weed...) and change who is on the Deck; members do
everything else; viewers and anyone not listed only read. With nobody listed, Deck is one owner, as before
(the way back: remove everyone else, then `deck people remove max --yes`). A
session acts with the role of the person who started it. This keeps honest people in their lanes; what guards the
shared state is who may push to its branch on GitHub.

## Live link: one deep-work slot (the CPU)

The Deck window (or `deck serve`, or `deck live`) runs a small in-memory server on `127.0.0.1:8766`. Every session's
hooks talk to it in milliseconds:

- **Slot.** Many sessions may work; only one does *deep work* (edit, write a file, a shell write, a git commit/push)
  at a time. Others are refused with the holder's name and keep doing reads and planning. The slot passes at each
  end of turn (Stop), after `deck yield`, after 600 s with no write (`DECK_SLICE`), or when the holder goes quiet for 30 min (`DECK_IDLE`). Sessions with
  an instruction waiting go first.
- **One slot per repo.** Each git work tree has its own slot, so sessions in two repos never wait on each other;
  in one repo, one at a time. An edit's repo is the git root of the file (a shell write or git move: the session's
  folder); a call that changes two repos needs both slots. `deck slot` shows one line per busy repo.
  `"slot_per_repo": false` in `DECK_HOME/config.json` goes back to one slot for everything.
  A big repo can be split: `"slot_split": {"GithubMaster": ["loadout", "workshop"]}` gives each named folder its
  own slot (the rest of the repo shares one). Split folders take no git claim across machines.
- **Tell.** `deck tell SID TEXT` (or the panel) queues an instruction. Only the slot holder gets it, mid-response,
  after its next tool call; at its end of turn Stop sends it back once to do it. Told by another session, it says so: it
  is not the user's word.
- **Bloat and retire.** At each Stop Deck reads the transcript's context size. When going on costs more than a fresh
  start (ski rental: reads at 0.1, writes at 1.25 of input price), Deck says so once. `deck retire SID` holds the
  session and prints its fresh start: the brief, the task's notes and library lines, and its last words.
- **Context scheduler.** `deck cpu` lists each session's context, what its task uses (the card plus the files of its
  last 90 minutes) and a verdict (`deck/sessions/cpu.py`). Rebirth stays on the fixed rule: on Max's 33 real sessions it saved
  48% of input-token cost, a fresh start sized to each task 41%. A session whose cache went cold (5 min) and holds over
  twice a fresh start is marked `swap`: resuming rewrites all of it.
- **Enforced where no window opens.** In a cloud session, with `auto_cycle` off, or with the live link down, the rule
  is enforced by the hooks alone (`deck/handoff/enforce.py`): the session is sent back once for its handoff, Deck saves it, and
  each later prompt in that session is held once with the reason (send it again to go on). A /clear or compaction
  ends it; `"rebirth_enforce": false` turns it off. `deck cpu place WORDS [--paths A,B]` names the session that holds a job's files in a
  warm, unbloated context (affinity), or says start fresh. `deck cpu replay [DIR]` runs both rebirth rules over your
  Claude Code transcripts (`~/.claude/projects`), scored as each rule assumes and honestly (charging a fresh start
  what it really re-reads); `deck cpu tune [DIR]` does the same for each `rebirth_at` dial value.
- **Give.** `deck give SID` (Max; a button on the dashboard) hands the slot over now, like a CPU preempting; the
  old holder waits first in line.
- **Status line.** `deck install --everywhere` sets Claude Code's status line (when you have none) to
  `deck ● slot: yours | ctx 41k | 1 for you`, so each session shows whether it may do deep work.
- **Fast.** Hooks on every tool call (post-tool, read-only pre-tool, the status line) skip loading Deck and talk to
  the link over one raw socket: about 22 ms per call as a whole process (bare Python is about 8), an edit about 40 ms,
  a round trip 1-2 ms (Linux, 2026-12-06). `deck speed` measures your machine.
- **Fresh start, opened for you.** `deck retire SID --restart` saves the fresh start in `DECK_HOME/fresh/` and opens
  a new terminal running `claude` with it as the first prompt, in the retired session's folder (desktop).
- **Down is harmless.** If the live link is not running, hooks allow everything and skip it for 60 s.
- **Locked.** Every request needs the token in `DECK_HOME/live_token` (mode 600) in the `X-Deck-Token` header and
  `Content-Type: application/json`, so no web page can reach it. Sessions cannot write DECK_HOME files.
- **Across machines, no tunnel.** With `"lock_remote": "origin"` in `DECK_HOME/config.json`, each live link (the
  desktop's, a cloud container's own) pushes a git claim (`refs/deck/slot/N`, deck/sessions/claims.py) whenever a repo's
  slot moves, and every machine's hooks fence on the newest claim. A cloud session and a desktop session in the
  same repo take turns; nothing connects the two machines but the repo's remote. A claim a day old counts as free (its
  machine went away). `deck tell` to a session this
  live link cannot reach goes through the shared state instead, and that session is given it at its next prompt.
- **Check it.** `deck verify` holds each fact Deck keeps against an independent source (state vs live link, slot
  vs git claim, task paths vs edits, handoff vs edits, done vs traces, notes vs git). `deck scale` measures how
  near each limit this Deck is.
- **Cloud.** Set `DECK_LIVE_URL` to a tunnel to the PC and give the token as a network secret header
  (`X-Deck-Token`) for that host. Never put the token in an env var or a repo.

## The OS layer: init, clock, exit status

Deck already played most of an operating system (the slot is the CPU, `give` preempts, `tell` interrupts, `archive`
reaps, cards page a session out). It had no `init`, no clock and no exit status, so Max picked every task, opened
every session and judged every result. `deck os` prints the whole map: each OS part, the Deck piece that plays it,
and whether it is built, new or in review.

- **Exit status.** `deck exit ID`: 0 proven (its gate passed at done and has not failed since), 1 regressed (its gate
  failed after done), 2 unproven (commits or evidenced steps, no gate), 3 on paper (no evidence). `deck exits`: every
  done task, and each flow's rate of returning 0.
- **init.** `deck init` picks the next task (nothing while a session runs the active one, the andon is pulled or the
  error budget is spent; else unblocking first, then tasks with a gate, then tasks with steps) and writes its boot
  card. `deck init --go` (Max) starts it and opens a session on it.
- **Clock.** `deck clock --every 5 --go` ticks init: when no session runs the active task, the next one is loaded.
  A task it loaded is not loaded again for 15 min (`--grace`) while its session boots. Ctrl+C stops it.
- **Pipes.** `deck pipe T3 T4`: T4 waits for T3 and its boot card starts with T3's output (exit status and last
  handoff). `--and` is `&&`: init loads T4 only if T3 exits 0. `deck pipes`, `deck input T4`.
- **fork / join.** `deck fork TEXT` from a session splits off a child on the same task for one side job. A session's
  fork waits as pending until Max opens it (`deck fork run F1`, or `deck clock --go`); Max's own `deck fork TEXT --go`
  opens at once. The child ends with `deck join F1 RESULT`: the result goes to the parent's inbox and to
  `deck forks F1`. At most `fork_limit` (3) open forks per parent.

## Memory that evolves

Notes are not a flat store. All of it is done by code; no model writes or reads memory for Deck. The whole design is in
[docs/HOW-DECK-WORKS.md](docs/HOW-DECK-WORKS.md).

- **Versions.** `deck note KEY TEXT` on a key that exists is a revision; `deck get KEY --history` shows the old texts.
- **Feedback.** A note Deck puts in front of a session is *shown*; `deck get KEY` is a *use*. Notes that sessions
  open rise, notes shown and never opened sink: rank = match x (0.5 + (used+1)/(shown+2)) x (0.5 + recency/2), and
  recency halves every 45 days (`memory_half_life_days`).
- **Episodes.** `deck done ID` writes `episode-ID`: the steps, the last handoffs, the files touched and the log lines
  of that task. The next task that shares its words gets a pointer to it in its card.
- **Recall.** At each prompt, up to 3 notes that match the prompt and that this session has not been given yet
  (`"recall": false` turns it off). Nothing matches: nothing is sent.
- **Working set.** Every Read and Edit is recorded per session (`DECK_HOME/workset/`); the card names the task's
  files (`FILES: deck/sessions/live.py (e3 r5), ...`), so a fresh session starts where the old one had to search its way to.
  `deck workset T5`.
- **Auto handoff.** A session that did deep work and ends without `deck handoff` leaves its last words as one.
- **Handoffs, read back.** A task keeps its newest 5 handoffs; every one is also kept for good (`DECK_HOME/handoffs-all/`,
  and the state branch's `deck/handoffs/`). `deck handoffs [WORDS]` lists or searches them, `deck handoffs show NAME`
  prints one, `deck handoffs --pull` copies the shared ones a fresh machine or cloud container lacks.
- **Fast at any size.** Past 500 notes, recall reads a word index (`DECK_HOME/memindex.sqlite`, stdlib sqlite)
  instead of matching every note: 5,000 notes 98 → 17 ms, 20,000 notes 309 → 109 ms per prompt, same answers. A
  changed note is indexed again before the next search.
- **Upkeep.** `deck memory`: most used, cold, stale, near duplicates; `deck memory archive KEY` takes a note out of
  every recall and card (`restore` brings it back). `deck recall WORDS` searches memory ranked.

The twelve steps that grew this memory, each with its design and status: `docs/ROADMAP.md` in the deck-lab repo.
Memory alone, for any MCP client: `deck memory-mcp` (or `deck install-memory FOLDER`).

## Context bank

What a session already holds is not sent again, and what it must not lose is kept outside it. All by code.

- **Repeated output.** A shell command run again in the same context gets one line ("the same output as your run 2")
  when its output did not change, or only the changed lines when they are under half of it. Each session and
  subagent is apart; a clear or compaction starts it over. `deck bank get HASH` gives the whole text back;
  `DECK_BANK=0` in front of a command or `"bank": false` lets output through. `deck bank` shows the bytes kept out,
  `deck bank bench` measures it on fixed cases, `deck bank replay` on your own Claude Code transcripts.
- **State packets.** `deck packet` builds a checkpoint from Deck's state: operating system in force, sealed paths
  and how each reopens, open steps and gates, cost ledger, refusals, the next move, and what it cannot carry.
  Saved as P1, P2... (never changed) when a task is done, at a handoff, a decision, a compaction, or the end of a
  session that edited; not saved when nothing binding moved. `deck packets` lists them, `deck packet check P3`
  says whether one is out of date. A compacted session is given one.
- **Protocol.** `deck protocol set FILE` puts standing orders in force: every session starts with them, word for
  word. When they ask that every number be computed or cited (SPARK), each answer's numbers are looked up in what
  the session ran and was told, and any found nowhere are sent back once. `deck protocol off` ends it.

## Library

`deck lib scan DIR` indexes 14 kinds (skills, agents, hooks, settings, MCP configs, plugins, CLAUDE.mds, strings,
flows, saved prompts, docs...) into `DECK_HOME/library.json` (not in the shared state). `deck lib find WORDS [--kind K]`
shows only real matches (one rare word or two common ones); `deck lib get NAME [PAGE]` pages one entry;
`deck lib add KIND NAME WHERE ABOUT` adds ideas, algorithms, bot swarms, anything. A session's start shows at most 3
notes and 3 library lines that match its task, as pointers, never contents. Inside an Obsidian vault (a folder with
`.obsidian/` or `VAULT.md`) every note is an entry too, minus the vault's own ignore filters; `.canvas` files and
each plugin a `marketplace.json` offers are entries, and a plugin that loads function-hook modules is a `mod`.

## Graphs, vaults, mods, brain's packs

Deck works across every repo next to it (and any in config `"repos"`):

- `deck graph find NAME` / `near NAME` / `path A B`: graphify's code graph (`graphify-out/graph.json`) of every repo.
  `deck graph fresh` says which graphs are behind their code; `deck run graph-update` rebuilds those
  (`graphify update --force`, no model call; a rebuild that loses half its symbols is undone).
- `deck vault list` / `links NOTE` / `broken`: notes, `[[wikilinks]]`, `[text](note.md)` links and backlinks in every
  vault. `deck vault export [DIR]` (string `vault-export`) writes Deck's projects, tasks, notes, decisions and log
  as a linked vault with a canvas, in `DECK_HOME/vault` by default; never inside a repo.
- `deck mods`: every plugin, marketplace plugin and mod in the repos, on or off here, and the command to turn it on.
- `deck packs WORDS` / `packs get PACK KEY` / `packs brace TASK`: brain's fractal-memory packs, read by brain's fz.py.

MCP tools: `deck_graph_find`, `deck_graph_near`, `deck_graph_fresh`, `deck_vault_links`, `deck_mods`, `deck_packs`.

## Autorun

`deck autorun on` (also a checkbox in the window and the dashboard) lets sessions run a string without a
permission prompt, but only an exact `deck run NAME [K=V]...` of a string that is not `confirm`, has no destructive
step, and may run where the session is. Anything chained (`;`, `&&`, `|`) still asks.

## The lace (braces)

Small stdlib modules on every hook event take work off the model: a check already decided on the same files is not
rerun, an Edit off by whitespace lands, a broken parse is refused before it lands, a repo's CLAUDE.md finish rule is
run by Deck, prompts like `status` are answered without the model. 31 of 36 are on by default; `deck lace` lists
them and says why the rest are off. `DECK_LACE=0` turns all off. Details: `docs/LACE.md`.

## Max's harnesses, run by code

Mechanisms taken from Max's protocol files and run by Deck, so a session does not have to hold the protocol to obey it:

- **Twin reads** (`twins` brace; MASTER_DOCUMENTATION_INDEX): a file with the same bytes as one already read in this
  context is refused once.
- **Orientation dumps** (`orient` brace; LOADOUT_CARD): before the first edit, `cat` of files the prompt did not
  name, or `find .`, is refused once.
- **Goal drift** (`drift` brace; HARNESS_COMPENDIUM part 2): three writes in a row to notes, plans or handoffs, none to
  the work, and the session is told once.
- **Reopen gate** (DO_NOT_REOPEN_LIST sec. 5): a prompt that matches a note tagged `sealed` gets the seal's verdict
  once per session, before any other recall. Seal with `deck note KEY TEXT --tag sealed`.
- **Controlled Fire** (v2.1; ported from fire_check.py): `deck fire FILE [--evidence FILE]` checks the header, grades,
  soft gaps, counter-example order, ending and traced numbers; `deck fire done CHANGES` says FIXED POINT REACHED or
  not; `deck fire gate OBSTRUCTION --objects A,B` writes the next-gate prompt. `deck protocol use CONTROLLED_FIRE`
  puts sections 0-2, 6, 9, 10 and 12 in force (the rest would pass the 9 KB start cap), and the Stop hook then holds
  every answer that makes graded claims to the same checks.
- **Experiments** (EVO v0.1, THE_IMPORT_LOOP, Recurrence Engine): `deck exp new NAME --metric M --predict V --budget N`
  registers before any result; `deck exp try|run` logs every try; tries marked `--noise` set the bar a champion
  must beat; the budget stops the run; `--plateau N` straight tries that beat nothing pause it until one comes
  `--resume WHY`. `deck exp show NAME`: WIN, NOT BEYOND NOISE, NO NOISE CONTROL or OPEN.

## Semantic routing: the right model for each call

One task makes many calls; most are routine. Deck reads each one by code (`deck/lace/sense.py`: meaning, difficulty,
language; about 0.02 ms) and routes it. `deck router` shows what every part decided and how long deciding took;
`deck router try "TEXT"` shows every decision for one ask.

| Build | What it does | Default |
|---|---|---|
| `subroute` (brace) | a subagent call with no model gets the cheapest that fits: routine to haiku, text in another script at least sonnet, hard keeps the session's model | shadow: logs only; `deck router mode act` (Max) |
| `misroute` (brace) | a routed-down call that comes back failed is retried one model up; a tier that fails too often starts higher | acts with subroute |
| `screen` (brace) | fetched text is read for injected instructions; a strong hit blocks sending secrets out until Max clears it | on |
| `egress` (brace) | secrets never leave in a call; personal data is stopped once; one address is told to Max | on |
| `think` (brace) | effort per call: low for routine, high for hard; tells Max when a session's effort does not fit the ask | on |
| meaning cache | `deck cascade` and the gateway hand back an answer of the same meaning and subject ("what's the error" = "figure out this bug") | on (`"semcache": false`) |
| subagent repeats | an Agent call that asks what an earlier one answered (same meaning, same agent type, same git HEAD and `git status`) is counted (`deck router cache`); "on" hands back the earlier answer instead of a new run | shadow (`"agent_cache": "on"` / `"off"`) |
| local model | Ollama, LM Studio or llama.cpp on this machine as a free first rung (`"local_model"` in config) | off until configured |
| cascade | masks secrets and personal data for cloud rungs and unmasks the answer; effort per question (`--effort`) | on |
| gateway | `deck router serve`: an OpenAI-compatible endpoint on 127.0.0.1 that runs all of the above | cloud calls off: `deck paid on gateway` |

## Holds

- Starting a task parks the old one and holds every session working on it. Starting it again wakes them.
- A session that edits outside its task's `--paths` gets refused; the second time it's held (`drift_limit` in
  `DECK_HOME/config.json`).
- A held session may only run deck commands, and cannot wake itself. Wake it with `deck wake SID`
  or the button. Desktop sessions show
  `claude --resume SID`; cloud sessions show their link.

## Rebirth: handoff, new session, archive (no hands)

When a session's context costs more to carry than a fresh start (the `rebirth_at` dial), Deck acts at the end of
that turn: it sends the session back once to reply with only its handoff (`Done / Left / Next / Watch`, at most 10
lines). At the Stop after that reply it saves the handoff (on the task, in `DECK_HOME/handoffs/SID.md`, first on the
card), opens the successor in the same folder, and archives the old session. A session that ran in the Claude
desktop app gets its successor there (`claude://code/new`, opener prefilled: confirm the folder, press Enter); a
terminal session gets a terminal that starts by itself, and its old process is closed. The successor's first start
in that folder is given the card by its SessionStart hook. Typing in the old window again un-archives it.
`DECK_HOME/config.json`: `"auto_cycle": false` (off), `"handoff_ask": false` (skip the handoff reply, use the card),
`"reborn_in": "app" | "terminal"` (default `auto`: where the old one ran). Desktop only.

## Archive

Sessions whose work is over leave the board by themselves (the live link sweeps every 60 s and at each session
start and end; `"auto_archive": false` in `DECK_HOME/config.json` turns it off). Archived when: a `/clear` started
its successor, `deck retire`/`swap` moved its task on, its task got a handoff and another session joined that task
after it, its task is done, or it has been quiet 30 min after a Stop with nothing open and nothing uncommitted.
Never when it holds or waits for the slot, has an instruction waiting, a tool is running, its transcript has open
items not in Deck, Max held it, or Max restored it once. `deck archive --dry` shows every verdict and why;
`deck archive list`; `deck archive restore SID` puts one back as it was (a resumed session comes back by itself).
The card is written at archive time when its last Stop left none.

## Strings

One TOML file each, in `deck/strings/` (shared through this repo) or `~/.deck/strings/` (this PC only). Fields are listed at the
top of `runner.py`. Safety:
- `locks = [...]`: two runs that hold the same lock never overlap (`--wait 300` to queue behind one).
- Steps that look destructive (rm -rf, force push, reset --hard, Remove-Item -Recurse...) need `confirm = true`; so does a run
  whose arguments make a step look so (`branch="main --force"`).
- A `confirm` string only runs from Max's button or `--yes` at Max's own terminal. A Claude session's run is queued. Unless
  its `roe = { branch = ["claude/*"] }` (rules of engagement) matches every argument the string is given: then a session may run it.
- `canary = "HOST"` (or config `canary_host`): a changed string runs only on that machine until it has passed once.

## C++ and Rust

```
deck rust tools\scan.rs ARGS     # compile once (cached by source hash), then run
deck cpp tools\pack.cpp ARGS     # c++ / g++ / clang++ / MSVC cl (set CXX to choose)
deck build DIR | native-test DIR # Cargo.toml -> cargo, CMakeLists.txt -> cmake (+ ctest)
deck tools                       # which compilers were found
```
In a string: `{ rust = "a.rs", args = "x" }`, `{ cpp = "b.cpp", std = "c++20" }`, `{ cargo = "test", dir = "..." }`,
`{ cmake = "test", dir = "..." }`. See `strings/native-demo.toml`.

## Cross-bred commands

Ideas taken from other trades (224 of them, in `docs/IDEAS.md` in the deck-lab repo); all 224 are built. `deck more` lists them.
All are off or silent until used.

| Command | What it does | From |
|---|---|---|
| `deck after ID BEFORE...` / `deck ready` | task prerequisites; start refuses until they are done; what can start | Make |
| `deck gate ID STRING` | `deck done` runs the string first and refuses when it fails; one that runs elsewhere counts by its last run since the task started | definition of done |
| `deck timebox ID MIN` | budget in minutes; the brief shows used/budget | Pomodoro |
| `deck andon TEXT` / `andon clear` | anyone stops the line: every working session held until Max clears it | Toyota andon |
| `deck protect GLOB` / `deck scope FILE` | files no session writes; check a file before editing | tripwires |
| `deck circuit N` / `deck flaky` | refuse a session's re-run of a string after N fails in a row; flip rates | circuit breakers, CI |
| `deck review [KEY ok\|stale\|gone]` | notes due for a truth check at 1/3/7/21/60 days | Leitner boxes |
| `deck note K T --probe CMD` / `deck prove [KEY]` | a note trusted only with proof: its command is run again when old, a note whose proof fails leaves recall, each change of state is kept on a chain | autotrade.2's "proven or marked", brain's doubt |
| `deck doctor` | health check: files, strings, flows, gates, link; starts the hooks and MCP server as Claude Code does; installed paths and skill copy current | preflight checklist |
| `deck bisect --good REV CMD` | the first bad commit, in a temp worktree (your checkout never moves) | git bisect |
| `deck notam TEXT [--hours H]` | a notice every brief shows until it expires | aviation NOTAMs |
| `deck intent ID TEXT` / `deck antigoal TEXT` | why the task exists; what the project must not do (both in the brief) | commander's intent, anti-goals |
| `deck reopen ID WHY` / `deck aar [ID]` | a done task back to todo; planned vs happened | returns desk, after-action review |
| `deck note ... --until D` / `deck decide ... --until D` | notes and decisions that expire; precedent shown on decide | apoptosis, sunset clauses |
| `deck run NAME --dry` | the filled steps, nothing run | rehearsal |
| `deck expire [--days N]` | drop queued strings waiting too long (Max) | statute of limitations |
| `deck nearmiss` | refusals by kind and file | near-miss reports |
| `deck appeal TEXT` | a held session's one line to Max, on the board | appeals |
| `deck wip N` | WIP warning | kanban |
| `deck amendments` | every config change, who and when | amendments log |
| `deck step ID TEXT --expect FILE` / `--verify` | a step ticks only when its file exists; a step two people must tick | poka-yoke, challenge-response |
| `deck cue ID N TEXT` | a cue shown at step N | cue sheet |
| `deck undo` / `note --embargo D` | put back the last local change (Max); notes hidden until a date | undo, embargo |
| string `needs` / `insure` / `fallback` / `pause` | tools it needs; save uncommitted work first (of new files 100 MB, and it names what it left); plan B; slow between steps | MEL, insurance, PACE, slow mode |
| `deck spike ID MIN` / `deck pick ID FROM N` | a never-extended budget; copy a step | permadeath, cherry-pick |
| `deck budget N` | error budget (Max) | SRE |
| `deck seed` / `grow` / `debt` / `promise --by` | dormant ideas; shortcuts with interest; dated promises in the brief | seed bank, ledgers, commitment devices |
| `deck predict` | outcome written before start | pre-registration |
| `deck ratchet` | a number that only improves | ratchet |
| `deck lent` / `sabbath` / `quorum` | give a string up and count asks; a day without runs; N sessions failing pull the andon (all Max) | Lent, sabbath, quorum sensing |
| `deck sham` / `fence on` / `hindsight` / `calibration` | prove a gate can fail; why the lines being removed are there (Max); what a failed attempt did achieve; forecasts scored | placebo control, Chesterton's fence, hindsight replay, Brier score |

## Trust: what keeps Deck safe to lean on

Each guard has a test that plants the fault it catches (`tests/test_hardening.py`). `deck trust` measures them all now.

| Guard | What it does | Off / see |
|---|---|---|
| Hooks never block | Any crash in a hook exits 0 with no output; a watchdog ends a hook after `DECK_HOOK_LIMIT` s (20). Event fields of the wrong type are cleaned, not trusted. `deck chaos` breaks state, config, input and the link 11 ways through the real entry. | `deck chaos` |
| State recovers itself | A broken `state.json` is set aside as `state.json.broken-TIME` and the newest good copy comes back from `DECK_HOME/undo/`; never silently emptied. Writes are whole or not at all (fsync, private temp file). | `deck doctor` |
| Errors are kept | Errors Deck catches go to `DECK_HOME/errors.jsonl` (capped). A test fails if any `except Exception` swallows one silently. | `deck errors`, `deck doctor` |
| Plain arguments | A value a caller passes into a string's shell line may hold only words and paths; system actions quote theirs (and refuse cmd.exe characters on Windows). Commands come only from Max's own TOML files. | |
| Claim receipts | At Stop, "tests pass" needs a test run after the last edit that really passed (not 0 tests, not "2 errors"). A test run that is not a pass is said at once. | `"claim_check": false` |
| Ask first | Reading a secrets file (`.env`, keys) or editing Claude Code's own settings (`.claude/settings*.json`, `.mcp.json`) asks Max. | `"ask_first": false` |
| Results survive the trim | Cut output keeps the result lines (`Ran N tests`, `N failed`) from the middle, errors first. | `deck trim off` |
| Doctor sees more | Hook commands start a program that still exists; GithubMaster's own doctor and its clinic (eight clinicians: one line naming who found what) run on this folder when it is here. | `deck doctor --no-ghm` |

The ideas behind the last four come from Max's SLOPOG archive (LEX-C and LEX-H lexicons, BRAID's receipts work):
`docs/IDEAS.md` in deck-lab, round seven.

## Where the code lives

`deck/` holds one folder per job in `deck help`, so the code for a job sits in the folder of the same name:

| Folder | Job | For example |
|---|---|---|
| `deck/see/` | See where things stand | insight, query, rent |
| `deck/work/` | Start or switch work | flows, guard, autopilot |
| `deck/step/` | Do the next step | bt |
| `deck/handoff/` | Stop and pass it on (`pass` is a Python keyword) | hooks, card, archive, trim |
| `deck/remember/` | Remember and find things | memory, vault, graph, blocks |
| `deck/sessions/` | Sessions and the edit slot | live, pool, claims, train |
| `deck/brace/` | Spare the model work | router, cascade, fuse |
| `deck/fix/` | Something wrong? | doctor, verify, winlint, harmony |
| `deck/run/` | Run a saved command list | runner, bank, operate, triggers |
| `deck/base/` | What every job imports | core, store, args, cli, plugins |
| `deck/interfaces/` | Every way to reach Deck | app, web, phone, mcp, control |

Also in `deck/`: `commands/` (one file per command), `lace/` (the braces), the data folders (`strings/`, `flows/`,
`triggers/`, `systems/`, `trees/`, `protocols/`), and four entry points that hooks and pip call by path (`entry.py`,
`hookrun.py`, `mcprun.py`, `memmcprun.py`).

Not in this repo: the benches that measure Deck, the idea lists, the roadmap and other notes from building it live in
the private repo **deck-lab** (max0wellseltzer-wow/deck-lab). A comment here that cites `bench/...`,
`docs/IDEAS.md`, `docs/ROADMAP.md`, `docs/NATIVE.md` or `docs/MAP.md` means that file in deck-lab.

## Adding a command: one file

A new command is one file, `deck/commands/NAME.py` (`deck scaffold command NAME "WHAT" --job JOB` writes it). The
file holds its help line (docstring), `USAGE`, `JOB`, `EXAMPLES` and `run(a, as_json)`. `deck help`, `deck help JOB`,
the typo guess, the MCP tool `deck_NAME` and a test of every example come from that file, so no shared file needs an
edit and two sessions adding two commands cannot conflict. `tests/test_plugins.py` holds two pawls: commands outside
`deck/commands/` and commands with no help line may only get fewer. `deck marginal` reads git history and says whether
each new command is getting cheaper to add (lines, shared-file edits, merge conflicts per command). See `deck/base/plugins.py`.

## Tests

`tests/test_contract.py` proves `docs/CONTRACT.md`: the Deck commands every repo's `CLAUDE.md` tells sessions to type.
`python -B tests/parallel.py` runs them on every core (594 tests: 125 s one at a time, 37-40 s on 4 cores; the suite
mostly waits). `python -m unittest discover -s tests -q` (or `deck run deck-selftest`) still works. CI runs them on
Max's own PC (a GitHub self-hosted runner: free, no Actions minutes), fails a run that leaves a file open, and runs
`deck chaos`. GitHub's own machines (Windows, Linux, macOS; Python 3.11 and 3.12) run only when the repository
variable `HOSTED_CI` is `on`.

Vercel runs the Linux checks on every push once a Vercel project is connected to this repository (`vercel.json`:
`python3 ci/vercel_check.py`, the unit tests with the open-file rule, then the chaos check). A failure fails the
deployment, so the commit gets a red "Vercel" status on GitHub; the output is in the Vercel build log. The
`deck-state` branch is not deployed. Windows checks (the native build, the Windows test run, the app import) stay on
the PC.
