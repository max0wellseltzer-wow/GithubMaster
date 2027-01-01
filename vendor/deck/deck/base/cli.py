"""deck: the command line. `deck help` lists everything; every command prints a few lines at most."""
import contextlib
import os
import re
import sys

from deck.base import args


GUIDE = """DECK GUIDE for Claude sessions (and any LLM): Deck is the control panel. Use it instead of reading files to
learn where things stand, and instead of your own memory to say what you did.

1. Start: read the brief (given at session start; again: deck brief). It names the ACTIVE task and its next step.
   Work only on that task, only inside its paths. If you are HELD, do no work: say so in one line.
2. Work the steps: deck next shows the next step. A step with a string: deck next --go runs it and ticks it.
   A step you did by hand: deck step-done N. Missing step: deck step ID TEXT.
3. Say what happened: deck log TEXT (short, one line, for every session to see).
4. Before you stop: deck handoff TEXT (what changed, what is left). The next session's brief starts there.
5. Remember across sessions: deck note KEY TEXT, deck recall WORDS, deck get KEY. Deck learns from what you open:
   a note you `deck get` ranks higher next time; one shown and never opened sinks. Revise a note under its key
   (the old text is kept). A done task becomes episode-ID, recalled by the next task like it. Matching notes reach
   you at a prompt on their own, never twice.
6. Commands: deck strings, then deck run NAME. A confirm string or a desktop string is queued for the user; that is fine.
7. Whole picture: deck board (--json for data). New work you found: deck task add TITLE [--flow NAME] (the user starts it).
8. One deep-work slot: only one session at a time may edit, write or move git history. If a pre-tool check says
   another session holds the slot, do shallow work (read, search, plan) or end your turn; Deck passes the slot at
   each end of turn. Done with deep work early: deck yield. Instructions from the user reach you mid-response: do them.
9. Library: deck lib find WORDS [--kind K] lists skills, agents, hooks, strings, prompts, docs and more by name;
   deck lib get NAME [PAGE] gives one in pages. Look it up instead of reading folders.
10. Code: deck graph find NAME (FILE.NAME works) gives symbol and file:line from every repo's code graph;
   deck graph near NAME shows its callers and callees. Use these before grep. Brain's packs: deck packs WORDS.
11. Momentum: deck momentum shows what got done today and this week, the streak and the nearest win. Finish things.
12. Automations: deck triggers lists what Deck does by itself (on task_done, step_done, session_start, ...). You may
   write one (deck trigger new NAME --on EVENT --run STRING | --do "start next"); it starts OFF until the user turns it on.
   Fire a custom event: deck trigger fire NAME. Settings: deck config (read only for sessions).

Through MCP the everyday commands are tools (deck_brief, deck_next, deck_log, deck_handoff, ...). Every other command
is one call away: deck_tool name=deck_<command> args={...}; deck_tool alone lists them by job."""

# What every MCP session carries in its system prompt: only what changes behaviour. The whole guide is `deck guide`.
MCP_GUIDE = """Deck is the shared control panel. The brief (deck_brief) names the active task and next step: work only on it;
if HELD, do no work. deck_log one line when something is decided, found or done; deck_handoff before you stop.
deck_recall WORDS before asking the user what an earlier session knew; deck_note KEY TEXT for a fact later sessions need.
A pre-tool denial that another session holds the slot: read, search or plan, or end the turn. More: deck_tool, deck guide."""

HELP = """deck — one command deck for the user and every Claude session (desktop and cloud)

 board [--json]                 the control panel: projects, tasks, sessions, queue, recent log (one page)
 brief [--json]                 the short page a session reads first (focus, active task, you, queue)
 guide                          how a Claude session works with Deck (also the MCP server's instructions)
 project add NAME --goal G [--done-when D]     |  focus NAME   (the ONE main project)
 task add TITLE [--flow F] [--paths "src/* docs/a.md"] [--step S]...  |  tasks [--all]
 flows | flow NAME                               reusable workflows: the steps a kind of task goes through
                                                 (task add --flow F --size small|large drops the other size's steps)
 start ID | done ID [NOTE] | park ID             one active task per project; starting one parks that project's other
 next [--go] [--task ID]                         the next step; --go runs its string and ticks it when it passes
 step ID TEXT [--run S] | step-done [ID] N       progress inside a task (ID defaults to the active task)
 boss [ID] N [--off] | park ID --freeze          the hardest step gets the strongest model | park with the diff stashed
 handoff TEXT [--task ID]                        where the work stands; the next session's brief shows it
 sessions | name SID LABEL | hold SID [REASON] | wake SID | forget SID | tidy [--hours H] | claim ID
 log TEXT | history [N]                          progress log shared by every session
 people [add NAME owner|member|viewer | remove NAME] | whoami   more than one person: roles (deck/base/people.py)
 scale [--json]                                  how near each limit this Deck is (write, recall, sizes), measured now
 repos [--json]                                  every repo: branch, ahead/behind, dirty files, last commit, stale branches
 verify [--json]                                 triangulate: each fact Deck keeps vs an independent source (deck/fix/verify.py)
 note KEY TEXT [--tag T]... [--because WHY] [--file F]... | find WORDS | get KEY [--history] | notes | unnote KEY
                                                 memory base; a revision keeps "was X because WHY"
 recall WORDS [--n N] [--tag T]                  memory ranked by match x usefulness x recency (notes, episodes,
                                                 decisions); a revised note keeps its history
 memory [--json] | memory archive|restore KEY     how memory evolves: used, cold, stale, near duplicates, episodes
 memory push                                     send this machine's memory use to the shared state (also at
                                                 session start, every 10 min): every machine ranks with all use
 memory distil                                   3+ similar episodes become one lesson (also at deck done)
 memory eval [--json]                            what memory saves: reads and tokens before the first edit, primed
                                                 sessions vs unprimed; how often a shown note is opened
 workset [TASK|SID]                              the files a task or session read and edited (cards name them)
 lessons [--json]                                what keeps recurring across finished work
 memory-mcp | install-memory FOLDER              Deck memory alone as an MCP server (remember, recall, get, forget,
                                                 files, lessons, questions, ask, answer, memory_report)
 replay [FILE] [--set KEY=VALUE]... [--json]    run a recorded day (config record: true) through Deck again in a
                                                 throwaway home: denies, holds, slot moves, context injected
 ask TEXT [--task ID] | answer KEY TEXT | questions    open questions: a handoff's Watch: becomes one too;
                                                 they ride on the card of matching work until answered
 coedit FILE [--support N]                       files that change with FILE (a commit missing one is flagged)
 graph find WORDS | near NAME | path A B | fresh | build [REPO] [--stale]   code graphs (graphify) of every repo
 fractal build [REPO|memory|self|patchwork] | loop [REPO] | zoom NAME   graph of graphs; loop feeds graphify
 vault list | links NOTE | broken | export [DIR]  Obsidian vaults: notes and links; Deck's state as a vault
 mods [--json]                                   every plugin, marketplace entry and mod in the repos; on here?
 packs WORDS | packs get PACK KEY | peek PACK | brace TASK   brain's fractal-memory packs, found by words
 strings | show NAME | run NAME [K=V]... [--wait S] [--bg] [--yes]          one-push command strings
 queue | approve QID | drop QID | worker [--once]                 strings waiting for the user / the desktop
 runs [N] | locks                                recent runs (logs in DECK_HOME/runs), busy locks
 rust FILE [ARGS] | cpp FILE [ARGS] | build DIR | native-test DIR | tools   C++ and Rust (cached builds)
 serve [--port P] [--worker S]                   the user's dashboard: a button per string
 app                                             the Deck program (its own window)
 shortcut | unshortcut                           desktop icon that opens the program
 open | stop                                     the browser dashboard instead (start+open / stop)
 remote set OWNER/REPO [--branch B] | remote off | sync          share state between desktop and cloud
 install [--everywhere]                          every new Claude session in any folder gets Deck (user settings)
 install --tools                                 Deck as a tool only: the MCP server for every session; no hooks, no skill
 install FOLDER [--lean] | uninstall FOLDER      Claude Code hooks + the deck MCP server (lean: memory off,
                                                 other-session tools denied)
 install FOLDER --save                           hooks + GithubMaster's lean-bone session levers (deck/interfaces/save.py),
                                                 no MCP server, no deck skill
 mcp [--full]                                    MCP server on stdin/stdout: Deck as tools for any LLM client; lists
                                                 5 everyday tools + deck_tool (the rest); --full lists all
 live [--port 8766] [--public]                   the live link alone (the window and serve start it): the slot,
                                                 mid-response instructions, context sizes; milliseconds a hook
 give SID                                        the user: hand the slot to SID now (the holder waits first)
 journal [--since N] [--as NAME] [--follow] | journal verify   every slot move, model/effort change, retire, in order
 x find|outline|show|map|where ARGS              look in 1 call (C++ engine when built: deck x build)
 fast build | fast                               compile the C++ floor for SessionStart + status line; time it
 lock [who|release] [--remote R]                 the slot across machines: a git push is the lock, epoch fences
 freeze [who|hold|release] [--branch B] [--remote R] [--force]   (freeze guard [REPO] [--off]: your terminal too)
                                                 main stays still while a session resolves conflicts against it:
                                                 taken by the hooks, ends when the resolution lands (deck/sessions/freeze.py)
 plan N [STAGE; STAGE...] [--due MIN]            say the job's stages FIRST (and its deadline): Deck allots the slot
                                                 (or gives it to a much shorter job) before tokens burn;
                                                 --bid P offers priority points when the user forces the auction
 route [policy] | route force NAME|off           which scheduling algorithm the live state picks, why, and its waits
 route unbury NAME                               bring back an algorithm the graveyard buried for its long waits
 route pick TASK | route table | route kinds     which model a task goes to: its kind's cheapest proven arm, else explore
 route mark KIND ARM right|wrong [--cost USD]    the user grades a run | route test KIND ARM STRING: the string's exit grades it
 route decide TASK | route refresh [KIND]        every dial for a task, who chose it and why | re-score the routers
 route pin|unpin KIND DIAL [V] | route switch N V   the user: freeze a cell | model_picks, fixed_only, explore, kill DIAL
 route veto [off] KIND DIAL V [DAYS]       the user: ban a value for a kind (or * for all) for DAYS (7); no args lists them
 route thumbs TS up|down | route label KEY KIND yes|no | route import BENCH | route revive KIND DIAL ROUTER
 decide TEXT [--why W] | decisions [--all]       a closed decision, append-only: it reaches the card of matching work
                                                 and is never reopened (the user only: decide --revoke ID WHY)
 card [SID]                                      the card a fresh session would get (as of its last Stop)
 packet [ID] | packet save [WHY] | packet check ID | packets     state packets: checkpoints generated from the state,
                                                 append-only, with quality tests and a staleness check
 bank [--json] | bank get HASH | bank bench | bank replay [TRANSCRIPT|DIR]...   repeated shell output: the same
                                                 output becomes a pointer, a changed one only its changed lines
 protocol [set FILE | show | use N | off | audit ANSWER TRANSCRIPT]   standing orders given whole at every start;
                                                 numbers in answers checked at each stop when the protocol asks
 rent [SID|TRANSCRIPT] [--json]                  what a session's context pays for: tokens x turns carried, by source
 slot [--json] | tell SID TEXT | yield [SID]     who holds each repo's slot (deep work: edits, shell writes, git moves);
                                                 an instruction given mid-response once SID holds it; pass it on
 sys [status|list|run|route|start|stop|ps] ...  operate brain, autotrade.2, GithubMaster, assay, Forge, Ember (deck sys help)
 pool | pool up N [--model M] [--effort E] [--cwd D] | pool run TASK [--route] [--after WID | --pair] | pool say WID TEXT | pool down
                                                 warm workers; one that outgrows its task is reborn from its card
 swap SID --model M [--effort E]                 move a task to another model/effort: a fresh session from Deck's card
 retire SID [--restart]                          hold a bloated session; print its fresh start (--restart opens it)
 archive [--dry] [--json] | archive SID [WHY] | archive list | archive restore SID
                                                 sessions whose work is over (reborn, retired, handed off, task done,
                                                 stopped clean) leave the board; auto every 60 s in the live link
                                                 (config auto_archive); restore puts one back as it was
 scaffold command NAME "WHAT" [--job J] [--dry]  a new command is one new file, deck/commands/NAME.py: help, MCP
                                                 tool and test come from it (deck/base/plugins.py)
 bt [NAME [--dry] [K=V]...] | bt check           behavior trees (deck/trees/): strings with fallbacks, retries, conditions
 cascade "Q" [--check C] [--rungs a,b] | stats   cheap model first, a check in code decides, bigger only on failure
 fuse | fuse reset                               one breaker for every paid launch: blows on a steady beat or a burst
 fact [NAME] | fact set NAME --probe CMD [--half 30m] | fact check FILE [--repo O/R]   claims that re-prove themselves when old
 anchor check|heal FILE [--at REV] [--write]      file:line and commit pointers in a note, followed across edits
 winlint [PATHS] | winlint cmd "BASH LINE"        Windows-only bugs caught on any OS; a bash line made PowerShell-safe
 knot "find slot | files | top 3 | outline"       chain the look blocks in one call (deck knot words: the vocabulary)
 train [BRANCH...] [--base main]                  which branches conflict (git merge-tree, no checkout); a clean order
 harmony [--top N]                                duplicate code across deck: the clone count may only go down
 router [try "T"|mode|screen|redact|cache|local|serve]  semantic routing: per call model, effort, cache, screens
 q SOURCE [FIELD OP VALUE]... [by F] [count]      ask Deck's records (tasks, runs, sessions, journal, fired...)
 lace [on|off NAME|all] | lace NAME ARGS...       braces that take work off the model (deck/lace/): a check re-run on
                                                 unchanged files is answered from memory, a held prompt never reaches
                                                 the model, CLAUDE.md finish rules run by Deck, ...; lace census
CROSS-BRED (deck more for details):
 standup [--hours H] | pulse | premortem [ID] | ready | flaky | doctor          read the work as other trades do
 after ID BEFORE... | gate ID STRING | timebox ID MIN | scope FILE...            dependencies, done gates, budgets
 andon TEXT | andon clear | protect GLOB... | circuit N                           stop the line, tripwires, breaker
 review [KEY ok|stale|gone] | bisect --good REV [--bad REV] CMD...                re-check notes, find what broke it
 notam TEXT | reopen ID WHY | aar [ID] | intent ID TEXT | antigoal TEXT | expire    notices, returns, reviews, why
 entropy | nearmiss | blindspots [ID] | splits FLOW | tag NAME | diff NAME          loose ends, refusals, gaps, timing
 checklist | discharge | understand TEXT | duck TEXT | appeal TEXT | setlist | playbook | corrections | links KEY
 wip N | halflife TAG DAYS | forget-topic WORDS | amendments                     the user's dials and memory upkeep
 kaizen | mm | lint | weed | 86 NAME | cue ID N TEXT | charged | undo | scout | warmup | shipped | tree
 step ID TEXT --expect FILE | --verify | note KEY TEXT --embargo DATE             proof files, two-person steps
 spike ID MIN | triage QID SEV | pick ID FROM N | synonym A T | budget N | scoreboard | prep | chaos
 seed | grow | debt | promise | ferment | predict | eta | reconcile | audit | subtract | serendipity | oblique
 compost | trace STRING | lineage | ratchet add|check                             round six (deck more)
 os | init [--go] | clock [--every MIN] [--go] | exit [ID] | exits   the OS layer: map, loader, clock, exit status
 pipe A B [--and] | pipes | input ID | fork TEXT | forks [FID] | join FID RESULT   pipes, fork/join
 savepoints | rewind | erratum | churn | lent | sabbath | quorum | fallow | mycelium | watershed | tides
 picklist | rail | tempo | cost | gemba SID                                       round seven (deck more)
 sham | fence on|off | hindsight ID | predict --p | outcome | calibration            the four best (deck more)
Any read command takes --json where it lists things: board, brief, tasks, sessions, queue, flows, strings, next.
"""


_bool, _sid = args.boolean, args.sid


def utf8_stdout() -> None:
    """Claude Code reads hook and command output as UTF-8; a Windows pipe defaults to cp1252."""
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")


def START() -> str:  # the screen `deck` shows alone, from deck/base/jobs.py
    from deck.base import jobs
    return jobs.start_screen()


def main(argv: list) -> int:
    argv = list(argv)
    if not argv:
        print(START())
        return 0
    if argv[0] in ("help", "-h", "--help"):
        from deck.base import jobs, plugins
        full = HELP + plugins.help_text(skip=jobs.commands(HELP))
        print(jobs.help_for(argv[1], full) if len(argv) > 1 else full)
        return 0
    cmd, rest = argv[0], argv[1:]
    if asks_help(cmd, rest):
        print(_help_on(cmd))
        return 0
    if cmd in SAVES_WORDS and len(rest) == 1 and re.fullmatch(r"--?[a-z][a-z-]*", rest[0]):
        print(f"deck {cmd}: {rest[0]} is a flag, not text; nothing saved. Usage:\n{_help_on(cmd)}")
        return 2
    from deck.base import core
    try:
        with core.command(rest) if cmd not in ("mcp", "memory-mcp") else contextlib.nullcontext():  # there each tool call is a command
            code = dispatch(cmd, rest)
        if not code and cmd in ("done", "handoff", "decide"):  # the state moved: a state packet when it is due
            from deck.run import bankcli
            said = bankcli.after(cmd, _sid())
            if said:
                print(said)
        return code
    except IndexError as e:
        usage = _usage(cmd) if "index out of range" in str(e) else ""  # Python's own, not a command's message
        if not usage:
            print(f"deck {cmd}: {str(e).strip(chr(39))}")
            return 2
        print(f"deck {cmd}: an argument is missing. Usage:\n{usage}")
        return 2
    except (KeyError, ValueError, TimeoutError, RuntimeError, PermissionError) as e:
        print(f"deck {cmd}: {_plain(str(e))}")
        return 2
    except BrokenPipeError:  # the reader went away (deck x | head): not a fault, and nothing more can be printed
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError):
            pass
        return 0
    except OSError as e:
        print(f"deck {cmd}: the live link is not reachable ({e}). Open the Deck window, or run: deck live")
        return 4


# These hand their words on to another program or a brace, so only a --help right after the command is Deck's to answer.
PASSES_ON = {"sys", "lace", "run", "bisect", "router", "mods"}


# These save what they are given for other sessions to read (or stop the line with it): a lone flag is a slip, not text.
SAVES_WORDS = {"handoff", "log", "note", "notam", "ask", "ask-max", "andon"}


def asks_help(cmd: str, rest: list) -> bool:
    """`deck CMD --help` and `deck CMD SUB --help` ask how to use CMD; they never do it. Until 2026-12-26 the word was
    taken as text: `deck andon --help` stopped the line for every session, `deck handoff --help` replaced the handoff."""
    at = 1 if cmd in PASSES_ON else 2
    return any(a in ("--help", "-h") for a in rest[:at])


def _plain(said: str) -> str:
    """Python's own words for a number that is not one, in plain words; any other message as it is."""
    m = re.match(r"(?:invalid literal for int\(\) with base 10|could not convert string to float): (.+)", said)
    return f"{m[1]} is not a number" if m else said.strip("'")


def _help_on(cmd: str) -> str:
    from deck.base import extras, jobs, kernel, plugins
    said = _usage(cmd)
    if not said and (cmd in extras.COMMANDS or cmd in kernel.COMMANDS):  # listed by `deck more`, or by nothing
        said = _usage(cmd, extras.HELP) or f"deck {cmd}: a command with no help line. Every command: deck more"
    return said or jobs.help_for(cmd, HELP + plugins.help_text(skip=jobs.commands(HELP)))


def _usage(cmd: str, full: str = "") -> str:
    """The help lines that name CMD as a command (a segment of the line starts with it), with their continuation
    lines; empty when the help has none. Shown when a command ran out of arguments. FULL: another help than `deck help`."""
    from deck.base import jobs, plugins
    full = full or HELP + plugins.help_text(skip=jobs.commands(HELP))
    out, keep = [], False
    for line in full.splitlines()[1:]:
        if line.startswith(" ") and not line.startswith("  "):
            keep = any(seg.split()[:1] == [cmd] for seg in _top_segments(line))
        elif not line.startswith("  "):
            keep = False
        if keep:
            out.append(line)
    return "\n".join(out)


def _top_segments(line: str) -> list:
    """LINE split at the " | " that sit outside [ ]: sub-command choices such as [who|hold] or find|outline stay
    inside one segment."""
    segs, cur, depth = [], "", 0
    for i, ch in enumerate(line):
        depth += (ch == "[") - (ch == "]")
        if ch == "|" and depth == 0 and line[i - 1:i] == " " and line[i + 1:i + 2] == " ":
            segs.append(cur)
            cur = ""
        else:
            cur += ch
    return [seg for seg in segs + [cur] if seg.strip()]


def dispatch(cmd: str, a: list) -> int:
    """Find the command and run it: a plug-in (deck/commands/NAME.py), then the COMMANDS tables of extras.py and
    kernel.py. No command lives here any more; tests/test_plugins.py keeps it that way."""
    from deck.base import extras, jobs, kernel, plugins
    as_json = _bool(a, "--json")
    if plugins.has(cmd):
        return plugins.run(cmd, a, as_json)
    if cmd in extras.COMMANDS:
        return extras.COMMANDS[cmd](a, as_json)
    if cmd in kernel.COMMANDS:  # the OS layer: init, clock, exit, exits, os
        return kernel.COMMANDS[cmd](a, as_json)
    print(f"deck: unknown command {cmd}.{jobs.nearest(cmd, HELP, set(extras.COMMANDS) | set(plugins.names()))} deck help")
    return 2


def entry() -> None:
    """The rest of the `deck` command: deck/entry.py (pip's `deck` and `python -m deck`) calls this for all but `deck x`."""
    utf8_stdout()
    sys.exit(main(sys.argv[1:]))
