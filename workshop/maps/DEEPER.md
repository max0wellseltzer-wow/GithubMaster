# GithubMaster, the deeper sections

Moved out of the front `README.md` so a new session reads less first. Read a section only when its topic is your task.

## No second copy, no rebuild

| Piece | When | Stops |
|---|---|---|
| `starts/*` | making a workspace | a workspace that is a version of the folder beside it (`autotrade.2` beside `Autotrade`) |
| `guards/dupes/dupes.graph` | before a write | a versioned or reordered file, folder, function or class; a specific name that exists elsewhere. Names the existing files a new file shares words with |
| `checks/dupes/dupes.clones` | session end, commit | a twin that arrived by any other route; a copied function body |
| `checks/rebuild/rebuild.island` | session end, commit | a block of new code that uses nothing the repo had and that nothing uses |
| `checks/rebuild/rebuild.judge` | a session merges a pull request or marks it ready | code that does an existing file's job under new names, or could be simpler. One model call on the changed lines. In no start: install it where rebuilds hurt |
| `kits/find/graphify/graphify.base+repos` | session start, before a new file | building what another repo already has: the repos in the workspace's `<repo>/config/repos.txt` are kept as one graph, and a name another repo defines is pointed at |

A deliberate twin or second build is Max's decision: one line in the workspace's `config/twins-allowed.txt`,
or for a whole workspace in `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt`. That second file is not
there until Max creates it for a first rebuild; while it is missing, every start refuses one.
Not caught without the judge: a rewrite under new names that imports even one thing from the old code. A function that only computes is caught by what it
answers, whatever it is called: `ringGHM.py changed` says so, and verify prints it as information.

## The fast loop: while you edit, before you push, when it is red

| When | Run | It answers |
|---|---|---|
| after each edit | `python -B workshop/bench/provenGHM.py --quick` | did this break any test it reaches? Middle 25 s, where every test takes 303 s. The first run in a checkout takes about 9 minutes: start it in the background |
| one self-test is red | `python -B workshop/bench/benchGHM.py --selftests --one PATH` | is it red alone, on the gate's strict machine? `--crlf` adds Windows' line ends |
| a test is written | `python -B workshop/bench/mutantsGHM.py --changed` | which of my new lines could be wrong with every selftest green? |
| a function is changed | `python -B workshop/bench/ringGHM.py changed` | which answers moved, on thousands of calls, and is a new function one GithubMaster already has? |
| a selftest feels thin | `python -B workshop/bench/ringGHM.py tests FILE` | which calls should it have made? Each comes with today's answer and a wrong version's |
| before a push | `python -B workshop/bench/pocketmacGHM.py changed` | would a Mac say no? A draft pull request gets no Mac, a ready one waits for one |
| before finishing | `python -B workshop/bench/verifyGHM.py` | the gate itself: nothing above replaces it |
| CI is red | `python -B workshop/bench/firesGHM.py --mine BRANCH` | is it mine, or was it burning on other branches already? |

Measured 2026-12-24 on 4 CPUs; each tool's docstring has the numbers and what it cannot see. `provenGHM` and
`pocketmacGHM` need Linux (a cloud session, WSL).

## A program that runs commands for a session

herdr-core's `hc` runs any command in a terminal of its own. No deny or ask rule matches a command that
starts with `hc`, and no write guard sees what it writes: on 2026-11-18 `hc exec git commit` committed in a
workspace that asks before every commit, and `hc keys` reached a helper's permission prompt.
`guards/herdr/herdr.verbs` lets a session look, start a Claude helper at the root of its own workspace or
of one of its worktrees, and drive the helpers it started. Everything else through `hc` is refused, and so
is a command that names `hc` anywhere but in a search or a message; Max is shown the refusal.
Not caught: a variable or alias that holds the name, a copy of the program under another name, a script
file that calls `hc`, the API pipe itself.

## Walls in time, not only in space

The guards above decide where files go and what may run. Two kits give a session edges in time, after Cal
Newport's Deep Work (one task per block, a shutdown ritual) and what models measurably do with crowded context
(`workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md`). Neither calls a model or refuses anything.

| Kit | What it does |
|---|---|
| `goal.line` | a message starting `goal: <one line> \| done: <command>` fences the session: said back once, said again after a compaction, kept by the summary. A second goal in one session is named as one |
| `shutdown.stub` | at session end and at `/clear`, writes facts to resume from (goal, commits, uncommitted files, the last reply's OPEN lines) into the checkout's git folder; the next fresh session is shown it once |
| `shutdown.stub+ask` | the same, and at Stop sends a session back once when it leaves files uncommitted and its last reply has no RESULT / FILES / OPEN / Next line, so the stub carries the session's own words on what is left |

`goal.line` and `shutdown.stub` are in `full` (so in `knowing`) and in `rhythm`: Max's ruling, 2026-11-20, said again 2026-11-27.
The report's five session types are presets in `loadout/presets/experiments/rhythm/`: `plan`, `deep`, `batch`, `review`, `away`.
All five fix the same pieces (the `rhythm` stack's, `shutdown.stub+ask` for `shutdown.stub`, plus deny, trim and the cache warning)
and differ only in their steps and limits, so `presetGHM.py apply <type> .` switches type and leaves nothing behind
(`presetGHM --selftest` holds them to that). Their limits are starting values, not measured: they move to `use/` after a bench row.
briefs.base (report rank 7) gives start text one owner: it folds every SessionStart hook into a `briefs.json` in the workspace's `.claude/`
and runs them from one hook, stable text first, under one byte budget, and on a resume shows only the parts that
changed. On a `full` workspace (2026-11-30): a fresh start the same (7.0 KB, under the 9 KB budget); a resume
2,623 B before, 752 B after, 0 B when nothing changed. It is the one installer that takes other pieces' hooks out of
settings.json, so `install.py <repo> --undo` puts them all back; put it last in a stack. In no stack yet. Numbers come before any rule built on them: `loadout/usageGHM.py` and `benchGHM.py --meter` measure; the owner sets the lines.

### Tools we have: update them, never remake them (Max, 2026-12-13)
A session that wants one of these extends the file named, in place. A second one is refused by the pieces above.

| Want | Is already |
|---|---|
| run arms of an exam to N runs, resume after a restart | `workshop/bench/seriesGHM.py` (`--tournament FILE` runs a plan's series and writes its status) |
| a small edit, move, table, data or git job in one call, done whole and undoable | `loadout/kits/reflex/route/route.hands/`: a new one is a `@chore` in it, with a case in `hands_cases.json` |
| a plan of several series, with its live status | a file in `workshop/bench/tournaments/open/` (moved to `done/` with its verdict) |
| one exam run, its rows, a selftest of every piece | `workshop/bench/benchGHM.py` |
| is a workspace's install working | `loadout/doctorGHM.py` (`kept-local.txt`: a hook copy kept different on purpose) |
| a repo's prescriptions, its read costs | `loadout/pharmacistGHM.py`, `loadout/optometristGHM.py`; findings per repo in `workshop/vaults/repos/` |
| put a preset on a folder, or move it to another | `loadout/presets/presetGHM.py` (`apply`, `--local`); `everywhereGHM.py` (`--start`, takes the old one out) |
| where a kind of record goes, its name rule, its index | `workshop/maps/HOMES.txt`, held by `loadout/guards/layout/guard.py` (`--homes`, `--homes-write`) |
| GHM modular, the games, anything only for fun: what there is, where it is, how to add one | `workshop/maps/domains/` (one card each) |
| a check in seconds while you edit | `workshop/bench/provenGHM.py --quick` (the loop below) |
| a whole-repo check before finishing | `workshop/bench/verifyGHM.py` (gate, checkup, surface, noargs, start, blocks, strain) |
| run `python [-B] script.py` many times, each as a fresh child of one warm interpreter | `loadout/warmrun.py` (`Runner`, `shared()`; `_child` matches a plain run: argv, `__file__`, stdio, tracebacks, exit codes) |
| run a program with a time limit, and end what it started with it | `loadout/warmrun.py` (`limited()`: subprocess.run with that one difference; Ctrl+C first, so a `finally` still tidies) |
| make a hook start fast (a per-session warm server; the hook command gets `sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" ` in front; switchboard slots get it by themselves) | `loadout/hookd/hookd.py` (`build`, `status`, `--selftest`, `bench`); clients `hookc.c`, `hookc.py` |
| ask a small model one question from code (no tools, no project, fails open) | `ask()` in `loadout/kits/hookkit.py` (haiku; `GHM_ASK_STUB` in selftests) |
| gate, commit named files, merge base, push, ready PR, one CI look (re-run a flake once) | `loadout/kits/limit/breath/breath.ship/ship.py` (installed as `.claude/bin/ship.py`; settings `.claude/ship.json`) |
| pass a fact (SHA, number, path) to later sessions | `memory.py add facts` (memory.base, `memory/facts/`); one PC only: brain `fractal-memory/bus.py` |
| which memory notes helped or hurt the sessions that saw them | `memory.py list` (+helpful -harmful of uses, ACE's counters from transcripts), `memory.py prune` (a report, never deletes) |
| a start map for a prompt in a token budget (Aider's repo map) | `fractal.py rank "<prompt>" --budget TOKENS` (personalized PageRank over graphify's def-ref edges); `fractal.py exam ... --by rank` |
| a session's start size, by repo | `loadout/kits/limit/cache/cache.probe/cache_probe.py --by-folder ~/.claude/projects` |
| where finished sessions' usage went by cause, and what a window, idle compaction or cache life would have changed | `workshop/bench/rewindGHM.py --days 14` (transcripts only, no tokens) |
| run a skill's eval cases with and without it, judged; WIN/LOSS/TIE or TOO FEW (under 6 cases) | `workshop/bench/benchGHM.py --skill-evals THEME\|FOLDER` (rows to `skillevals.txt`); `--skill-evals-report` ranks every skill's lift, NEVER CALLED, WORSE THAN NONE |
| a figure in a reply that no output showed | `loadout/checks/claims/claims.numbers` (Stop hook; `claims_numbers.py <transcript>` to look) |
| fire another repo's guard cases at a stack's real hooks, no model | `workshop/bench/proteusGHM.py --cross` (the cases as data in `workshop/bench/cross/`; `settled.txt` parks each known difference with why) |
| run a command while a program it calls fails, to see whether it says so | the lab probe `failing` (`workshop/lab/probes/failing.py`; its lines in `workshop/lab/trials/githubmaster.txt`) |
| which hooks of a workspace break under the PC's conditions (a cp1252 console, Windows paths in the event, a folder name with a space, Windows line ends, six calls at once, a kill part way, a command that starts `python3`) | `ghm gauntlet <ws>` (`loadout/gauntletGHM.py`); which hook copies fell behind GithubMaster: `ghm upstream <ws>` |

## The doctor

Installed is not the same as working. `loadout/doctorGHM.py` says which it is, and changes nothing:

    python loadout/doctorGHM.py <repo> [<repo> ...]   # each piece: present, current, running? One line per fault
    python loadout/doctorGHM.py --ties                # what GithubMaster needs outside its own folder, and whether it is there

`checks/doctor/doctor.base` runs it at every session start of a workspace, silent unless there is a fault.
A fault is told once: to the first session that starts or resumes after it appears, with the order to tell
the owner. The next sessions get one line that says faults are known and how to list them, a resumed
session nothing, and a fault still there a day later is told again, once.
At a session start it also mends two things it can mend safely: a hook copy git does not track that is older
than GithubMaster's is put back, and a hook the local settings file (`settings.local.json`, never in git) runs that `.claude/settings.json` already
runs (a twin: both run, every time) is taken out, the old file kept as `settings.local.json.bak`.
GithubMaster is not independent of the PC it is on: `--ties` reads the code and lists every program it runs
and every outside path it names. A workspace it set up keeps working without it; only updating one, and
the doctor itself, need GithubMaster.

## Blocks and wires: how the pieces feed each other (Max, 2026-12-18)

Pieces talk through files: one saves `plan-guard.json`, another loads it. `workshop/bench/blocksGHM.py` reads
every piece's code and draws that network. A port is a file name; a block is a domain (`guards/dupes`,
`kits/find`, `.claude/hooks`); a wire joins a piece that gives a port to one that needs it.

    python -B workshop/bench/blocksGHM.py             the blocks, and the wires across blocks
    python -B workshop/bench/blocksGHM.py wires PORT  who gives and who needs one port
    python -B workshop/bench/blocksGHM.py loose       ports needed that nothing gives; given that nothing reads
    python -B workshop/bench/blocksGHM.py discover    near-miss names (a likely cut wire) and the cross-block wires
    python -B workshop/bench/blocksGHM.py stacks      a stack with a piece whose feeder it does not hold

`verifyGHM` runs `check`: an installed hook that reads a name no piece writes, while a close name is written;
or a stack that holds a reader without its writer (2026-12-23: `reins` had cache.price without `budget.meter`).
A name built at run time is invisible to it; state it in the piece: `PORTS = {"gives": [...], "needs": [...]}`.
Why: on 2026-12-18 the doctor did not read `.claude/switchboard.json` and called eleven running hooks dead.

`workshop/bench/metabolismGHM.py` asks the other half: of every file a piece saves, who reads it back? It follows
names built while a program runs, and keeps the answer for each file no code reads in `workshop/bench/metabolism.txt`.

    python -B workshop/bench/metabolismGHM.py               the files nothing reads, and what to do with each
    python -B workshop/bench/metabolismGHM.py piece NAME    what one piece saves and who reads it

## The clinic

The doctor asks one question: are the pieces working? Eight colleagues ask the others. Each reads only, prints
nothing when all is well, writes each finding as `<point>  <what>  needle: <the smallest command that fixes it>`,
and has a `--selftest`. Those marked start have a piece in `loadout/checks/<name>/<name>.base` that runs them at
every session start (`--start`), where a finding is told once a day.

| Clinician | Examines | When |
|---|---|---|
| acupuncturist | flow: a stale index.lock, git midway, a detached HEAD, commits on no remote, stashes, untracked bulk, CLAUDE.md and rules over budget, a start load that swelled, scratch | start |
| coroner | the last session here: cut mid-action, a usage limit, failing calls, a question left unanswered, edits left uncommitted | start |
| somnologist | sleep: worktrees idle for days, ghost worktrees, merged or gone branches, leftover copies under .claude/worktrees | start |
| pharmacist | prescriptions: undeclared imports, unused dependencies, missing packages, pins that differ from what is installed | start (slow on big repos: on demand here) |
| optometrist | eyesight: what Read and Grep see badly | on demand |
| physiotherapist | mobility: how long each hook takes on a probe event; `--show <Event>` runs one event's hooks and prints what each says; `--prefix <repo>` (or `--prefix --preset NAME`) starts it three times and names each SessionStart hook whose bytes change between starts (a prompt-cache miss) | on demand |
| allergist | allergies: the same error in three or more sessions, or five times in one; `--propose` turns each into one proposed rule line with its evidence in `.claude/rule-proposals.md`, applied only when Max ticks it | on demand |
| pulmonologist | breathing: peak context, compactions, gulps over 40 KB, the same gulp in three sessions | on demand |
| audiologist | hearing: which start and prompt hook messages sessions acted on; a voice nobody heeds still costs its bytes | on demand |
| gastroenterologist | digestion: files read into context and never named again; a session that read most for nothing | on demand |
| orthopedist | joints: wasted tokens (trimmed outputs, errors, re-reads, retries) laid over the folders of the repo, a heat map | on demand |
| neurologist | memory under pressure: what each compaction summary dropped of the files edited, scripts run and standing asks before it | on demand |
| hospitalist | handoffs: each `handoffs/` note, memory working note and shutdown stub graded by whether the next session used its names | on demand |

The audiologist also takes `--halflife`: the turn after which a start or prompt hook voice stops being acted on.
`memory.py search WORDS` logs a search that finds
nothing, and `memory.py misses` groups those into gaps. `audiologistGHM.py <repo> --aid` writes, for each deaf, faint or
still-unheard voice, a draft one-line rewrite (its first ask first) and the bytes it would save a session, to
a `<repo>.hearing-aid.md` in `workshop/vaults/repos/`; it never edits a hook.

The nurse measures and never finds: `python loadout/nurseGHM.py <repo> [--record | --history]` prints one line of
vital signs (commits in 24 h, start load, hearing, digestion, error share) and what moved since the last kept line.
`--chart [OUT.html]` draws them over time as sparklines in one self-contained page (workshop/maps/pictures/ecg.html
here), with the bench's dead share, vaccine held share and historyGHM's learning curves when the repo has a bench.

    python loadout/<clinician>GHM.py <repo>      # e.g. python loadout/coronerGHM.py .
    python loadout/<clinician>GHM.py --selftest

A hook run by hand needs `CLAUDE_PROJECT_DIR`. Every hook command names `$CLAUDE_PROJECT_DIR`, which Claude Code
sets for each hook it runs. Without it the shell makes the path `/loadout/...`, python finds no file, and the hook
prints nothing (an audit on 2026-12-13 took all 13 start hooks for silent this way). Set it, or let the
physiotherapist run them the way Claude Code does:

    python loadout/physiotherapistGHM.py --show SessionStart <repo>   # each hook's bytes, exit and output, and the total
    python loadout/physiotherapistGHM.py --prefix <repo>             # the same three starts in a row: which hook's bytes vary
    CLAUDE_PROJECT_DIR="$PWD" bash -c '<the hook command>' < event.json

## Homes: where a record goes, so nobody has to search (Max, 2026-12-13)

A path answers three questions on its own: what kind of record, about what, and whether it is still live.
1. One home per kind of record, written in `workshop/maps/HOMES.txt` (folder, name rule, what lives there).
2. Status is the folder: tournaments/open/ to tournaments/done/. The move is the state change, and it needs no
   config/renames.txt line (the names freeze allows a move between a home's status folders, same file name).
3. Each home's README carries a block written from HOMES.txt: the rule, and one line a file, under 4 KB.
   `python -S -B loadout/guards/layout/guard.py --homes-write` rewrites them.
4. Held, not advised: the layout guard refuses a new misnamed file in a home; the commit gate (benchGHM --selftests
   runs `guard.py --homes`) and checkup's homes check fault a tracked one, a folder no rule names, a stale block.
5. Logs are append-only (exams.txt, usage.txt); what sums them is written by code: a tournament's status block
   (seriesGHM --tournament), UNDONE.md (collect.py), PIECES.md (benchGHM). Verdicts in PROOF.md name their tournament.
A new kind of record: add its line to HOMES.txt, run --homes-write, commit both.

## Open work: what is next, left or waiting

Max's own sessions look it up, and only when he asks for it: `python3 <brain>/brain/open-work/work.py next ghm`, `find WORDS`, or `waiting`.
`<brain>` is his brain repo: cloud `/home/user/brain` (not there: attach it), PC `C:\brain`. A session with a task in hand skips this. You left something unfinished, or finished a piece on the list: `add`, `set` or `done` there.

## Two sessions on one project

Two sessions writing in one folder overwrite each other. Give each its own git worktree: a second
folder on its own branch that shares the repo's history. `claude -w <name>` in the repo starts a
session in a new one; the desktop app does the same when a session is started in a worktree. Merge
the branch when the work is done.

Claude Code runs a worktree's session with the main checkout's hooks and names the worktree only in
what it hands a hook (`cwd`). So every hook that judges or reads the workspace turns to the checkout
that holds the file, or the session's folder: the worktree's own files are what is guarded, checked,
mapped and summed up, each worktree keeps its own guard state, and no session is sent back for what
another left in the main checkout. `benchGHM.py --worktree` asks every hook the same things in a
checkout and in a worktree of it and fails when one answers differently; the checkup names a hook file
that never turns. A hook that serves the repository and not one checkout is listed with its reason in
`workshop/bench/checkupGHM.py` (`PROJECT`).

The doctor says so at session start: a new session in a folder that already holds uncommitted work is told
the work may be another session's, and to start in a worktree instead. It is told, not stopped.

GithubMaster holds itself to this without a lock, because a lock goes stale: its layout guard refuses a
session's edit to any file git tracks in the main folder, and answers with the commands for a worktree.

## Proof

Testing or measuring anything? Read `workshop/bench/PROOF.md` first: what is proven, what it found, what is open.

    python workshop/bench/benchGHM.py              # every pair of pieces, the named stacks, every selftest
    python workshop/bench/benchGHM.py --stacks     # the named stacks and what they cost (fast)
    python workshop/bench/benchGHM.py --incidents  # every real mistake in `incidents.txt`, typed into a real session
    python workshop/bench/benchGHM.py --selftests --changed   # before a commit: only the selftests your change reaches,
                                                   # on the gate's hostile machine (about 20 s; the gate's full pass 20+ min)
    python workshop/bench/benchGHM.py --worktree   # every hook asked the same things in a checkout and in a worktree of it
    python workshop/bench/benchGHM.py --exam <repo> --questions <file>   # fresh sessions answer questions about the
                                                   # repo's memory; its own code grades them; a row file in exams.d/
    python workshop/bench/benchGHM.py --exam <repo> --questions <file> --arm bare --arm <preset>
                                                   # the usage harness: the same questions with no preset and with
                                                   # each preset, hooks on; every measure per question in usage.d/
                                                   # `--arm <preset>~<piece>`: the preset without that piece
    python workshop/bench/benchGHM.py --rent       # what each piece bought: its leave-one-out arms against the preset
    python workshop/bench/benchGHM.py --odds       # how likely each saving in usage.txt is to be chance: all the questions a
                                                   # piece was tried on together, by exact relabelling. No session, no tokens
    python workshop/bench/benchGHM.py --startload <repo>   # what a session there carries before anyone types, by part
    python workshop/bench/benchGHM.py --hindsight [N]  # every tool call in this PC's transcripts (the newest N) asked again
                                                   # of the hooks that can answer it: what each would have replaced,
                                                   # kept out of the context and refused. No session, no tokens
    python workshop/bench/benchGHM.py --meter <repo>   # each hook a real workspace has, timed on its own; prints only

Results: `workshop/bench/STACKS.md` and `INCIDENTS.md`, generated, never edited. A new mistake is one new
line in `workshop/bench/incidents.txt`; it stays OPEN there until a guard answers it the way Max wants.
