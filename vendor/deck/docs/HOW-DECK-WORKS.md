# How Deck works

Deck is the control panel that Max and every Claude session share: one state, one set of rules. It rests on three
ideas:

1. **Code does the bookkeeping, not the model.** Status, memory, scheduling, trimming and rebirths are plain Python
   (with a little C++). None of it spends model tokens.
2. **Context is rent.** Whatever a session reads is re-read on every later turn. So Deck hands a session as little as
   possible, and only what fits its work: an 8-line brief, a 1.5 KB card, pointers instead of contents, the head and
   tail of long output. Memory that sessions open is kept close; memory they ignore fades.
3. **One thing at a time, per project.** Each project has ONE active task; the focus project leads the brief. In each
   repo one session at a time may do deep work (the slot). A session that wanders off its task is put on hold.

---

## 1. The three layers of state

| Layer | Where | Speed | Holds |
|---|---|---|---|
| Slow truth (`core.py`, `store.py`) | `DECK_HOME/state.json` (default `~/.deck`); optionally the `deck-state` branch of a GitHub repo through `gh api` | ms locally | projects, focus, tasks (steps, paths, handoffs), sessions and holds, notes, log, run queue |
| Fast RAM (`live.py`) | a server on `127.0.0.1:8766`, saved to `live_ram.json` each second | 1-2 ms | the slot and its waiting line, instructions waiting for sessions, context sizes, model/effort, skill transitions, the journal |
| Machine files | `DECK_HOME/...` | n/a | `library.json`, `memory.json` (note usage), `recall/` (what each session was given), `workset/` (files each session touched), `cards/`, `fresh/`, `out/` (whole outputs), `runs/`, `journal.jsonl` |

**Op-sourced.** Every change to the slow truth is a named function marked `@op` in `core.py`, called as
`core.change("task_start", tid="T3")`. With a remote set, `store.mutate` pulls the newest copy, replays any pending
ops plus this one, and pushes with the sha it read. If another machine wrote first, it retries; if the remote can't be
reached, the op waits in `pending.jsonl` for the next `deck sync`. A waiting op
keeps the numbers it gave out here (`made`); when another machine gave out the same ones, the sync gives new numbers and
the ops after it follow. Because ops are deterministic over their arguments,
anything machine-local (such as the files a task touched) is passed in as an argument, never read inside the op.

**The invariant** lives in `core`: at most one task is active in each project. `task_start` parks that project's
old task and holds its sessions (another project's task goes on); starting a task again wakes them. A new session
takes the active task of the project named in its folder's path (`core.project_of`), else the focus project's.

---

## 2. Hooks: how Deck steers Claude

`deck install --everywhere` writes the hooks into `~/.claude/settings.json`, the MCP server into `~/.claude.json`, the
skill into `~/.claude/skills/deck` and the status line. Most hooks are **HTTP hooks** that Claude Code POSTs straight
to the live link, so no process starts. SessionStart and PreCompact must be commands; the C++ `deckfast` binary
answers them in about 2 ms and falls back to Python. Every hook **fails open**: if Deck breaks, Claude goes on.
A crash exits 0 with no output, a watchdog ends a hook after `DECK_HOOK_LIMIT` s, and the reason goes to
`DECK_HOME/errors.jsonl` (`deck errors`). A broken `state.json` comes back from `DECK_HOME/undo/` on its own.

| Event | What Deck does |
|---|---|
| SessionStart | Joins the session to the active task. Injects the brief and up to 3 matching notes and 3 library lines, ranked by usefulness and counted as shown. After a `/clear` or a compaction (a rebirth), it injects the old session's card instead. |
| UserPromptSubmit | A held session is told it is on hold. Otherwise: memory **recall** (notes that match the prompt and haven't been given to this session) and, with `card_delta`, the card lines that changed. Nothing new means nothing is sent. |
| PreToolUse | A held session may run only plain `deck` commands. An edit outside the task's `paths` is refused; at the second, the session is held. Sessions can't touch `DECK_HOME` or the token, and can't pass `--yes`. Autorun lets a safe `deck run NAME` through. **Deep work** (edits, shell writes outside temp folders, git moves) needs the slot. |
| PostToolUse | Records the file in the **working set**. Hands the slot holder any `deck tell` instructions, mid-response. Cuts long shell output to head, tail and error lines (`trim.py`), with the whole saved to `DECK_HOME/out/`. |
| Stop | An instruction still waiting blocks the stop once. Otherwise the slot passes on. Measures the context size, snapshots the card, and applies the bloat rule; a bloated desktop session is reborn. |
| SessionEnd | Leaves the live link and passes the slot. **Auto handoff**: a session that did deep work and gave no handoff leaves its last words as one. |
| PreModelSwitch / PostModelSwitch | Asks before re-sending a big context to a new model and names the cheaper `deck swap`. Records the model. |
| PreCompact | Tells the summary to carry the card word for word. |

The hot path (`hookrun.py` + `fastlink.py` + `trim.py` + `workset.py`) imports nothing from Deck. It talks to the live
link over one raw socket and takes the full path (`hooks.py`) only when it has to.

---

## 3. The slot: one deep-work CPU

`live.py` keeps `slot = {sid, until, waiting, since, epoch}`.

- **Taking it.** The first deep-work call takes a free slot; other sessions join the waiting line and are told who
  holds it. `deck wait` blocks until the slot is yours without spending turns.
- **Passing it on.** It passes when the holder's turn ends and someone waits; after `DECK_SLICE` (600 s) with no
  write; when the holder sends no hook for `DECK_HEARTBEAT` (300 s) while others wait; or when the holder is idle for
  `DECK_IDLE` (1800 s).
- **Order.** A session with an instruction from Max goes first. Otherwise the shortest stated job goes first
  (`deck plan N`), aged by its wait (`DECK_AGE`), so a long job is never starved.
- **Preemption.** `deck give SID` hands the slot over now; the old holder waits first in line.
- **Fencing.** Each move of the slot bumps `epoch`, so work stamped with an older epoch is stale. Across machines,
  `claims.py` uses git itself as the lock: pushing a new ref `refs/deck/slot/<epoch>` succeeds for exactly one
  claimant.

---

## 4. The token economy

- **The bloat rule** (`live.bloated`). Each turn re-reads the context at the cache-read price (0.1); a fresh start
  costs one cache write (1.25) of a small context. Once the extra re-read cost since the last big drop equals one
  fresh start, the session is bloated.
- **Rebirth** (`cycle.py`, desktop). At Stop: write the card, open a new `claude` in the same folder with the same
  model and effort, then close the old process (only one named `claude`, re-checked just before closing). In the
  cloud, the next `/clear` or compaction starts from the card instead.
- **Warm pool** (`pool.py`). Idle `claude -p` stream-JSON workers wait for work (an idle worker sends no request). A
  worker that outgrows its task is swapped for a standby that starts from the card, under the same worker id.
- **Paid ideas** (`paid.py`). What starts paid workers or holds back budget is off until Max turns it on with
  `deck paid on NAME`: understudy, crossdock, symbiosis, reorder, futures. `deck paid` lists them.
- **The card** (`card.py`), at most 1.5 KB, built by code from state:
  `GOAL / DONE / NEXT / ONLY IN / HANDOFF / WHERE IT STOPPED / UNCOMMITTED / CLOSED, NEVER DO AGAIN / FILES / LOOK UP
  ONLY IF NEEDED / FIRST LINE OF YOUR ANSWER`. When the card is too big, the later parts are left out first; the
  confirmation line always stays.
- **Accounting.** `deck rent` shows which sources a context keeps paying for (tokens x turns carried). `deck saved`
  shows the tokens Deck kept out of contexts. `deck journal` is the hash-chained log of every slot move, model or
  effort change, retire, rebirth and bloat call.

---

## 5. Memory that evolves (`memory.py`, `workset.py`)

Before, Deck's memory was a flat key-value store: written once, shown whenever its words matched, and never told
whether it helped. Sessions re-learned the same things, revisions overwrote facts, finished work left no trace a later
task could find, and every fresh context explored the code from scratch. Now memory has a life cycle, all of it run by
code.

```
                 write ──► note (versioned) ◄── revise: old text kept in history
                                │
      shown at session start ◄──┤──► recall at a prompt (only new, matching notes)
                                │
             deck get = USE ────┤ usefulness = (used+1)/(shown+2); recency halves every 45 days
                                │
           cold / stale / dup ──┴──► deck memory ──► archive (out of every card and recall)

  task done ──► episode-ID (steps, handoffs, files, log) ──► recalled by the next task like it
  Read/Edit ──► workset/<sid>.tsv ──► card FILES: where the work lives, so a fresh context needn't search
  end without a handoff ──► auto handoff from the last words
```

**Ranking.** `rank = strength x (0.5 + usefulness) x (0.5 + recency / 2)`. Strength comes from `library.matching`:
one rare word or two common ones, otherwise no match. An unrelated note is never shown, so recall costs nothing when
nothing fits.

**Shown vs used.** A show is cheap (one line). A use (`deck get`) means the session judged the note worth opening. The
ratio is a Beta(1,1) estimate, so a new note starts at 0.5 and moves with evidence. Counts are per machine
(`memory.json`) so a hook never writes the shared state.

**Never twice.** `recall/<sid>.json` remembers what each session has been given, across session-start lines and
prompts. A rebirth is a new session id, so it may be given a note again: its context no longer has it.

**Episodes.** At `deck done`, the CLI gathers the files the task's sessions touched and passes them to the `task_done`
op, which writes `episode-<ID>` (at most 900 bytes). The next task that shares its words sees `episode episode-T3` in
its card's look-up pointers.

**Working set.** `Read`, `Edit`, `Write`, `MultiEdit` and `NotebookEdit` each append one line (time, read or edit,
path relative to the cwd) on both the fast and the full hook path. The card ranks files by edits, then reads.

**Auto handoff.** The live link remembers each session's first deep-work time. At SessionEnd, if the task's newest
handoff is older than that, Deck saves the session's last words as `auto <sid>`. The next brief starts where the work
actually stopped.

Commands: `deck recall WORDS [--tag T]`, `deck get KEY [--history]`, `deck memory [archive|restore KEY]`,
`deck workset [TASK|SID]`. MCP: `deck_recall`, `deck_get`, `deck_memory`, `deck_workset`. Config in
`DECK_HOME/config.json`: `recall` (default on), `recall_top` (3), `memory_half_life_days` (45).

### What the roadmap added (docs/ROADMAP.md in deck-lab)

| Step | What it does | Where |
|---|---|---|
| 1 Measure | Reads and tokens before the first edit, for sessions Deck primed with memory vs not; how often a shown note is opened | `deck memory eval` |
| 2 Misses | A searched `deck get` or a near-duplicate note links the session's words to that note, so recall finds it next time | `memory_links.json` |
| 2 Wasline | A revision says why: "was X because WHY" | `deck note K T --because WHY` |
| 3 Co-edit | Files that change together; a commit missing one is flagged | `deck coedit FILE` |
| 4 Lessons | 3+ similar episodes become `lesson-*` (common files, steps, watch items, do not redo); episodes keep *nogo* lines | `deck lessons`, `deck memory distil` |
| 5 Panel | A Memory tab and dashboard section: flags, archive, restore, distil | window, `deck open` |
| 6 Stale | A note knows its files; one that git changed after the note marks it "maybe stale" | `deck note ... --file F` |
| 7 Shared | Use counts from every machine add up (grow-only rows in the shared state) | `deck memory push` |
| 8 Questions | A handoff's Watch: becomes an open question on matching cards until answered | `deck ask`, `deck answer`, `deck questions` |
| 9 Card layout | Over the cap, a card keeps the optional sections this project's sessions actually use | `cardstats.json` |
| 10 Affinity | The slot prefers a waiter that already read the file it wants to change | live link |
| 11 Replay | Record a day of hook traffic; replay it under other rules and compare | `deck replay FILE --set K=V` |
| 12 Memory server | The memory alone over MCP for any client | `deck memory-mcp`, `deck install-memory` |
| 13 Proven | A note can carry a proof: a command with a half-life, or a claim in the brace book. Its state (proven, unproven, stale, wrong) is worked out from records and follows its line wherever it is handed over; a wrong note is never offered unasked. `deck prove` runs the commands again and records each change of state on a hash-linked chain | `deck note K T --probe CMD [--half 1d]`, `--proof book:ID`, `deck prove`, `deck/remember/proof.py` |

---

## 6. Deck by itself (`triggers.py`, `boot.py`, `connect.py`, `momentum.py`, `settings.py`)

**Triggers.** `core.change` is the one door every change goes through, so it is where Deck reacts: after an op is
applied (on the machine that made it, never on a replay of another machine's op), `triggers.fire(op, args, result)`
looks for trigger files listening for that op or an event made from it (`all_steps_done`, `run_ok`, `run_failed`,
`session_start`; the SessionEnd hook adds `session_exit`; `deck trigger fire NAME` any other). Matching is in-process
and cheap (the files are cached by mtime); only a match starts anything, a detached `deck trigger act NAME` that
carries who made the change (`CLAUDECODE`) and the chain depth (`DECK_TRIGGER_DEPTH`, stopped at 3). A trigger may
run a string (same rules as `deck run`) and workflow commands only.

**Boot.** A repo set up with `deck boot` carries `.claude/deck_boot.py`. Each hook runs it; it stands aside when the user settings
already have Deck, else finds Deck (DECK_SRC, the cached path, the repo itself, next to it, ~/deck, C:/deck) or, at
SessionStart only, clones it once into `DECK_HOME/src`. On its first start on a machine it writes a `deck` command to
PATH and runs `deck remote set $DECK_REMOTE`. Then it execs `hookrun.py` (or `mcprun.py`). If nothing is found it
exits 0: the session goes on without Deck. The `deck` command is a launcher in `/usr/local/bin` (else `~/.local/bin`)
that points at the Deck folder; one that an older Deck wrote (no `-P`: it could load a project's own `deck/` folder) is
named by `deck doctor` and written anew by any `deck install`. It is not written on Windows, when a `deck` is already on PATH, with `DECK_NO_SHIM=1`
(Deck's own tests set it), or when the Deck folder is under a temp folder: that launcher would outlive the folder
and break every later `deck` call on the machine. A temp folder is the system one (`TMPDIR`), `/tmp`, `/var/tmp`,
`/dev/shm` and the macOS ones, never `/`; a Deck reached through a link that lives in one counts too. Each session
start then says so on stderr, with the command to type in place of `deck` (`PYTHONPATH=FOLDER python -P -m deck`). To
get the `deck` command, set `DECK_SRC` (or `DECK_HOME`, where Deck is cloned) to a folder that lasts. A relative
`DECK_SRC` is kept as a whole path. `deck unboot` takes out only what boot wrote: its server's entry in
`enabledMcpjsonServers` goes with the server, and a `settings.json` or `.mcp.json` left holding nothing is removed.

**Connect.** Each LLM app's MCP file gets a `deck` entry (Codex: a marked TOML block); a `.deck-backup` is kept the
first time and only Deck's own entry is ever taken out.

**Momentum.** Ticked steps carry `at`, runs carry `t`; momentum counts finished things by day (UTC) for today, the
week and the streak (a day not started yet does not break it).

---

## 7. Everything else

- **Strings** (`runner.py`): named command lists in TOML with `where`, `locks`, `confirm` and `steps`; a step can
  compile and run C++ or Rust (`lang.py`). Exit codes: 0 passed, 1 failed, 2 refused, 3 queued for Max, 4 busy lock.
  Steps that look destructive must be `confirm`, and a session's run of a `confirm` string is queued for Max.
- **Flows** (`flows.py`): task templates (`feature`, `bugfix`, `session-review`). `deck next --go` runs a step's
  string and ticks the step when it passes.
- **Library** (`library.py`): indexes 14 kinds of things (skills, hooks, MCPs, agents, strings, docs...).
  `deck lib find` shows only real matches; `deck lib get` pages one entry.
- **Ways in**: the window (`app.py`), the browser dashboard (`web.py`), the CLI (`cli.py`), the MCP server
  (`mcp.py`), and the skill (`skills/deck/SKILL.md`). Max-only commands are kept by the skill's rule plus the hooks.
- **Safety**: the live link needs a token (mode 600) and JSON, so no web page can reach it. Sessions can't write
  `DECK_HOME`. When the link is down, everything is allowed and it isn't retried for 60 s.
