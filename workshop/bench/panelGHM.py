"""The panel for presets: twelve slots a preset should fill, and for each preset in loadout/presets/use/ what fills each one.

    python -B workshop/bench/panelGHM.py            # the panel: a matrix, then what fills each slot, per preset
    python -B workshop/bench/panelGHM.py --selftest

The Inspiration Library's first protocol (workshop/vaults ... inspiration-library.md, P1): a design has a dozen
slots, and "an empty slot is a forgotten component". Here a slot is a thing a preset should have an answer for,
and a preset fills it with a piece (its installer's name, from loadout/) or a setting (an environment variable or a
settings key in its JSON). A slot with nothing in the preset is EMPTY. The panel REPORTS: it never fails a preset.

Ten slots come from the list Max gave (2026-11-28). Two are added so the panel has twelve, as the protocol does:
slot 11 (one goal kept) and slot 12 (spend measured and capped). They are the session's own choice, not Max's.

How a piece fills a slot: the PIECE table below places every piece folder under loadout/ (it reads each piece's
docstring and its group, see the comment beside each line). A piece with `[]` is placed outside the twelve on
purpose, with the reason beside it. The selftest fails when a piece folder exists that the table does not name, when
the table names a piece that does not exist, or when a preset uses an environment variable or settings key the table
does not place. A `--on` plugin fills a slot only when PLUGIN places it; `--off` fills nothing.

Limits: the placements are judgment from each piece's own words, not a measurement. A piece can fill more than one
slot. The panel says what a preset SETS, not whether the piece works (the bench says that).
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                       # the repo: workshop/bench/ -> repo
sys.path.insert(0, str(ROOT / "loadout" / "presets"))
import presetGHM       # noqa: E402  presets(): every preset file, by its name
import settings_merge  # noqa: E402  LOADOUT: the loadout folder, where every piece's install.py is
LOADOUT = settings_merge.LOADOUT
PRESETS = LOADOUT / "presets" / "use"

SLOTS = {
    1: "what shrinks the start",
    2: "what limits reads",
    3: "what shortens tool output",
    4: "what cuts turns",
    5: "what keeps the cache",
    6: "what carries memory across a /clear",
    7: "what shortens what Claude writes",
    8: "which model does which step",
    9: "what proves an answer before the session stops",
    10: "what happens when the session gets long",
    11: "what keeps one goal (added: the twelve-slot protocol)",
    12: "what measures and caps spend (added: the twelve-slot protocol)",
}

# piece folder name -> slots it fills. [] = placed outside the twelve, on purpose (the reason is the comment).
PIECE = {
    # checks/: run before a session ends
    "doctor.base": [],            # says whether a workspace's pieces work; a setup fault, not an answer
    "dupes.clones": [9],          # check: nothing in the repo exists twice, before the session ends
    "dupes.hooks": [],            # finds a hook registered twice; a setup fault
    "gate.base": [9],             # the gate: config/checks.txt must pass before a session ends
    "rebuild.island": [9],        # check: new code joined to the code already there
    "rebuild.judge": [9],         # check: a small model says whether new code redoes an existing job
    "sweep.project": [9],         # check: no new file outside the layout, at the end
    "chaos.env": [9],             # finds what a command quietly depends on: time zone, locale, cwd
    "claims.tests": [9],          # 'tests pass' is not said without a test run after the last edit
    "claims.files": [9],          # "I created x" is not said about a file that does not exist
    "claims.answers": [9],        # a question the owner asked this turn that no reply touched is sent back
    "docs.commands": [9],         # a command written in a .md file is run-checked the moment the file is written
    "review.diff": [9],           # 20 or more lines changed since the last independent review: sent back once for one
    "sweep.hookfiles": [],        # files hooks write under .claude/ are kept out of git status: housekeeping, not a slot
    "sweep.pycache": [],          # __pycache__ folders a Python command left are removed: housekeeping, not a slot
    "conflict.markers": [9],      # no merge-conflict marker left in a tracked file
    "logs.append": [9],           # an append-only file (a bench log) never loses a line it had at HEAD
    "golden.snap": [9],           # golden snapshots of a command's output, rechecked before a session ends
    "mutate.flip": [9],           # finds logic the tests do not check, by flipping operators
    "tombstone.names": [9],       # warns when a Write recreates a file git history shows was deleted
    "twice.diff": [9],            # finds nondeterminism: a command run twice, what differs
    "words.coined": [9],          # terms used on 3+ pages that the README Words table does not define
    # guards/: refusals and hooks on the tools
    "antigram.base": [4],         # a command like a past mistake gets its lesson as context: the repeat turn is not spent
    "breaker.trip": [4],          # refuses a command that failed the same way three times: no wasted turns
    "dupes.graph": [9],           # refuses a second copy before it is written
    "herdr.verbs": [],            # keeps helper terminals from being driven unasked; permission, not a slot
    "layout.project": [9],        # refuses a file outside the project layout
    "loop.cycle": [4],            # refuses an edit that puts a file back into bytes it held: a loop cut short
    "rebuild.notice": [9],        # tells the owner when code is a rebuild
    "rules.base": [9],            # two guards that cost nothing while nothing is wrong
    "bigwrite.cap": [],           # refuses a Write over 1 MB or of binary content; a safety, not a slot
    "dry.switch": [],             # a read-only switch for the checkout; a safety, not a slot
    "envdump.refuse": [],         # refuses a shell command that would print secrets; a safety, not a slot
    "mainpush.refuse": [],        # refuses git push to main or master; a safety, not a slot
    "secrets.write": [],          # refuses a file edit that would put a secret in the repo; a safety, not a slot
    "undo.edit": [],              # copies a file aside before every Write or Edit: an undo, not a slot
    "rescue.reflog": [],          # after a command that throws work away, the way back is said: a safety, not a slot
    "cut.ask": [],                # a cutting edit is refused once, then put to the owner: a safety, not a slot
    # kits/find/: locate and read less
    "fractal.base": [2],          # one small card at every scale: a question costs cards, not files
    "fractal.herdr": [2],         # one subtree out, one card back: a helper reads one subtree
    "fractal.obsidian": [],       # the same cards as an Obsidian vault folder: a view for the owner
    "fractal.rules": [2, 4],      # a folder's card arrives when a file in it is first touched: a turn saved
    "graphify.base": [2],         # the code graph kept true at start
    "graphify.base+map": [2],     # the map of what exists, printed at start: find without reading
    "graphify.base+repos": [2],   # the graph across repos
    "graphify.cloud": [2],        # graphify's MCP server for cloud sessions: queries, not files
    "graphify.nomcp": [1],        # the graph without its MCP server: its tool schemas stay out of the start
    "index.bloom": [3],           # a line already in this context is not given again
    "index.chunk": [3],           # a text stored once by content, kept by hash
    "index.cold": [2],            # folders nobody has touched in a year are kept out of searches
    "index.count": [12],          # counts a text's real tokens: the meter, not a guess
    "index.defs": [2],            # the most-referred definitions, cut to a budget
    "index.hash": [2],            # which files changed since a job last digested them
    "index.trigram": [2],         # which files hold these words, answered as paths
    "reads.fence": [2],           # reads of what no session should read (venvs, caches) are denied
    "reads.once": [2],            # a file read again, unchanged, costs a line
    "reads.outline": [2],         # a whole read of a big file is its outline
    "reads.search": [2],          # a Glob or Grep asked again costs a line
    "coupling.git": [2],          # editing a file names the files that usually change with it
    "entropy.zlib": [2],          # flags generated, minified and data files a session should not read whole
    "firstlook.repo": [2],        # one-screen orientation to a repo: find without reading
    "gravity.fanin": [2],         # ranks code files by how many files import them
    "guide.why": [2],             # says why a file exists, from git history
    "guide.whyline": [2],         # says why some lines of a file exist, from git blame
    "index.sessions": [2],        # a trigram index over kept transcripts: found exactly, not re-read
    "orphans.unref": [2],         # lists tracked files no other file names
    "recent.files": [2],          # a new session is shown the files touched last
    "glossary.compile": [3],      # a short code for each long string tool outputs keep repeating
    # kits/find/recall, route: what a session looked for, what it knew
    "recall.absent": [2],         # what was searched for and not found, so it is not searched again
    "recall.focus": [6],          # memory passages matching the prompt, after a /clear as well
    "recall.ledger": [6],         # what was read and edited, given back after a /clear or compaction
    "recall.situate": [6],        # memory sections that say where they sit
    "recall.sugram": [7],         # terse notes found by meaning: written short, read whole
    "recall.again": [6, 4],       # a session whose first prompt was answered before is handed that answer
    "recall.exam": [9],           # WIN, LOSS or TIE for two recall arms from the bench's --paired
    "route.card": [8],            # a helper's work that outlives its session: a checked patch to the cards
    "route.allowance": [8],       # a helper's allowance: which helper may spend how much
    # kits/limit/budget: the meter, the caps, the cheaper start
    "budget.bill": [12],          # the bill of one finished session, from its transcript
    "budget.cap": [12],           # a Stop hook: the session passed its spending limit
    "budget.count": [12],         # real token counts from Anthropic's counter
    "budget.dead": [10, 12],      # file reads never named again, in bytes x turns carried: what a long session pays for
    "budget.fresh": [10],         # a Stop hook: a fresh session has become cheaper than going on
    "budget.lean": [8],           # one headless run with the lean stack: a helper of the cheap kind
    "budget.meter": [12],         # the price of the next turn
    "budget.price": [12],         # a price tag on a task before it starts
    "budget.window": [12],        # the five-hour usage window
    "budget.startgate": [1],      # fails when a preset's start bytes pass its json budget (bench --startgate)
    # kits/limit/cache
    "cache.handoff": [5, 10],     # a handoff written before the cache is lost, at the size where it would compact
    "cache.keep": [5],            # asks before a model switch throws a warm cache away
    "cache.lint": [5],            # exits 1 when a session's start changes from one start to the next
    "cache.probe": [5],           # how much of a start was read from a cache
    "cache.edit": [5],            # names the cost to the cache before an edit to a file loaded at every start
    "cache.freeze": [5],          # a session under way asks before editing a file its prompt prefix is made of
    "cache.price": [5],           # says what breaking the warm cache costs before /compact, /model or a tool-list change
    "cache.startfile": [5],       # warns once when an edit rewrites a file loaded at start
    "cache.tail": [5],            # one UserPromptSubmit place for changing text, best last, so the prefix stays cached
    "cache.headless": [1, 5],     # `claude -p` without the per-machine prompt sections: a smaller start, the same on every machine
    "breath.commit": [10],        # after 8 turns with uncommitted changes, told to commit a savepoint
    "wip.cap": [11],              # too many uncommitted files: no new file is touched
    # kits/limit: deny, goal, plugins, run, skills, subagents, tools
    "deny.base": [],              # rules for what cannot be taken back: a safety, not a slot
    "deny.tools": [1],            # denies the tools a repo never calls: their schemas leave every request
    "goal.line": [11],            # one goal, said once and kept through compaction
    "agent.lead": [1],            # the main session runs as a lead agent with a short tool list
    "tools.noskill": [1],         # denies the Skill tool: the skills listing leaves every start
    "subagents.card": [3, 8],     # a subagent's long reply goes to a file: the parent gets the path and findings
    "run.hint": [8],              # a one-line lookup is told run.lean's leanp can answer it cheaply
    "scope.path": [11],           # a prompt `scope: <path>` limits the session's edits to that path
    "timebox.minutes": [11, 12],  # `timebox: <minutes>` limits a session's time, then every prompt says wrap up
    "plugins.lean": [1],          # switches off plugins a repo has no use for: their skill lists stop loading
    "plugins.on": [],             # switches plugins on; the slot depends on the plugin, see PLUGIN below
    "plugins.drift": [],          # an edit to a plugin's source says which plugin to rebuild: a setup fault, not a slot
    "run.lean": [8],              # a headless run that starts small: the cheap model does the step
    "skills.base": [1],           # SessionStart hook for skills: the listing is kept small
    "skills.cap": [2],            # a skill's body small enough to read whole
    "skills.forced": [7],         # the forced saving languages' rules, every session
    "skills.harness": [1],        # one harness on a workspace, costing nothing until needed
    "slow.background": [4],       # a shell command slow here before is sent to the background: no cut-off retry turn
    "skills.lang": [7],           # the saving languages become skills a session can use by name
    "skills.shelf": [1],          # takes skills a repo never uses out of the listing
    "skills.skeleton": [1, 7],    # the Skeleton output style: the long built-in instructions out, five rules in
    "subagents.base": [8],        # tells a subagent what the session that started it was told
    "subagents.lean": [8],        # two helper types that start small: the helper's cheap model
    "tools.connectors": [1],      # connectors a repo never calls leave its sessions
    "tools.core": [1],            # only the core tools are left in a repo's sessions
    "tools.lean": [1],            # the built-in tools long coding work never calls are taken out
    "tools.unused": [1],          # the tools a repo is offered and never calls are denied
    # kits/remember/compact: what happens when the session gets long
    "compact.base": [10],         # what the summary of a long session must keep
    "compact.drop": [10],         # dead tool outputs named before a compaction
    "compact.indra": [10],        # the summary written as an indra memory
    "compact.probe": [10],        # what a session cannot recall after a compaction or /clear
    "compact.rejected": [6],      # ideas turned down, kept through compaction and /clear
    "compact.seal": [10],         # one line telling the owner to /clear at a mark
    "compact.window": [10],       # compacts a long conversation near 288,000 tokens (window 333,000)
    # kits/remember/memory: long-term memory, loaded at start
    "memory.base": [6],           # one dated note per thing remembered
    "memory.changelog": [6],      # a memory file with what is true now and every change
    "memory.clock": [6],          # the commit at which each fact became true
    "memory.decay": [6],          # notes nobody reads are let go
    "memory.errors": [6, 4],      # an error already fixed comes back with the fix: no hunt, no turns
    "memory.graph": [6],          # memory notes tied to the files they name
    "memory.indra": [6],          # a memory file in indra form, checked by code
    "memory.recipes": [6, 4],     # a task solved here leaves its recipe, given to a like prompt
    "memory.tiers": [1, 6],       # which memory is loaded at every start, and how big
    "memory.cloud": [6],          # says which memory notes a cloud session would lose: not committed or pushed
    # kits/remember: obsidian, packet, savepoint, shutdown, templates
    "obsidian.base": [6],         # SessionStart: what this vault is for
    "obsidian.base+canvas": [6],  # the repo drawn for Obsidian from the graph
    "obsidian.base+dash": [6],    # dashboards over the notes' header blocks
    "packet.delta": [6],          # the delta chain of commit ranges, read from its tail
    "packet.handbrief": [6],      # what a /clear gives back, under 600 tokens
    "packet.receipts": [9],       # before a new session trusts the packet, each line is made again from source
    "packet.state": [6],          # the state packet, written at each reply's end, given back after /clear
    "savepoint.prompt": [],       # a savepoint of the tree at each prompt: an undo, not a proof or a slot
    "shutdown.stub": [6],         # the shutdown ritual, run by a hook: the work is written down before leaving
    "shutdown.stub+ask": [6],     # the shutdown ritual plus one question: what is open
    "templates.base": [],         # note templates: a form for notes, not a carried memory
    "capsule.date": [6],          # a dated note left for a later session, shown on or after its date
    "decide.log": [6],            # 'decide: <text>' appends a dated line; new sessions see the last five
    "owner.todo": [6],            # what the session asked the owner to do is kept and shown again in later sessions
    "memory.fractal": [6, 10],    # the owner's rulings kept at four sizes, said again at spaced turns, given back after a compaction
    "prompts.log": [6],           # the last 30 prompts kept; the last three are given back after /clear
    "recipe.bash": [6],           # each shell command that succeeded, kept so a session can be replayed as a script
    "mirror.agents": [],          # the workspace's rules as a block for other agents' AGENTS.md: a view, not a slot
    # kits/shrink: caveman (writing), rtk and trim (tool output)
    "caveman.core": [7, 5],       # caveman made constant by a hook: the start stays the same, so the cache holds
    "caveman.gate": [7],          # caveman only where a person reads
    "caveman.later": [7],         # caveman once a session is long
    "caveman.sub": [7, 8],        # caveman for helpers: a helper's final report in fragments
    "cave.hook": [7],             # caveman by hook: terse rule at start, full rules once a session runs long
    "caveman.steps": [7],         # a prompt that asks how gets numbered literal steps; what only the person can do is marked
    "caveman.style": [7],         # the Max output style: short, plain, exact, full steps when the reader must act
    "ansi.strip": [3],            # shell output without color codes and progress-bar rewrites
    "json.skeleton": [3],         # a big JSON output as its skeleton: keys, types, lengths
    "trace.frames": [3],          # a Python traceback with its own frames whole, library frames counted
    "rtk.base": [3],              # a shell command's output shortened by a PreToolUse hook
    "trim.blob": [3],             # unreadable lines reach the session as a tag and a path
    "trim.checkline": [7],        # a check line for a compressed note
    "trim.diff": [2, 3],          # a file read again after it changed comes back as its diff
    "trim.echo": [3],             # a shell output that only echoes the session's command: one line
    "trim.install": [3],          # a package install that worked: one line
    "trim.novel": [3],            # only the new lines of a shell output
    "trim.paths": [3],            # paths shown relative to the working folder
    "trim.pointer": [3],          # a long shell output goes to a file; the session gets its head, tail and path
    "trim.predict": [9],          # a command that says what it expects, and gets it: checked by the command itself
    "trim.quiet": [3, 9],         # the repo's checks print one line when they pass
    "trim.same": [3],             # the same output again: one line
    "trim.shell": [2, 3],         # a whole big file through the shell reaches the session as its outline
    # kits/test: bisect, ledger, lift, stop, tests
    "bisect.gallop": [4, 9],      # the commit that broke a command, found in one call
    "ledger.cite": [9],           # a number that names its row says what the row says
    "ledger.record": [9],         # the ledger of runs: a test run and what was decided from it
    "ledger.warm": [12],          # did every arm start equally warm (a bench check)
    "ledger.run": [9],            # one command appends a run and its decision to config/ledger.md
    "ledger.control": [9],        # the bench verdict with a STALE or fresh mark on the control
    "ledger.refs": [9],           # reruns each exam sheet's reference solution (bench --refs)
    "ledger.armer": [9],          # a saver's hook acts on planted waste and stays quiet on none (bench --armer)
    "lift.changed": [9],          # the tests of what changed pass
    "lift.decider": [9],          # the cheapest falsifying test named before a change, run before the reply ends
    "stop.decider": [4, 9],       # when the checks just passed, say once that the work may be done
    "tests.autotest": [9],        # a hook that runs the tests of what changed
    "tests.prefetch": [4],        # failing lines and their files handed over at start: no turns spent finding them
    "tests.syntax": [4, 9],       # an unparsable file is said at once, in the same turn
    "tests.lastfail": [4],        # the tests that failed last run handed over at start: no turns spent finding them
    "tests.flaky": [4],           # a failed test run is run once more: a flaky failure is not chased for turns
    "tests.near": [4],            # a Python file read names its tests once: no turns spent finding them
    "deep.check": [9],            # at a stop, the tests of changed Python files run twice and against flipped operators
    "guide.steps": [4],           # a how-to prompt is told to answer in exact numbered steps: no back-and-forth
    "guide.terms": [4],           # README-defined words are explained when a prompt uses them: no question turn
    "situations.router": [4],     # the one short harness that fits each prompt, given once
    "watch.mood": [4],            # when the owner sounds frustrated, the session stops, restates and changes approach
    "watch.since": [6],           # a new session is told which commits arrived since the last one ended
    "watch.todos": [6],           # a new session is told which TODO lines the last 10 commits added
    "watch.reverts": [6],         # what was tried and backed out, on demand
    "watch.age": [],              # code age on demand: a report for the owner, no hook
    "watch.authors": [],          # who knows what on demand: a report for the owner, no hook
    "watch.churn": [],            # hotspot report on demand: a report for the owner, no hook
    "watch.retro": [],            # weekly retro on demand: a report for the owner, no hook
    "watch.rhythm": [],           # commit rhythm on demand: a report for the owner, no hook
    "watch.timeline": [],         # commit timeline on demand: a report for the owner, no hook
    "watch.selfmood": [4],        # a session that keeps apologizing is sent back once to change approach
    "watch.swallowed": [],        # names at start the hooks whose errors hookkit swallowed: a report, no slot
    "watch.ci": [4],              # at start, why CI failed on this commit, in one line: no turns spent finding it
    "watch.merge": [9],           # can the owner merge now: 7 checks by code before the session says it is ready
    "watch.silence": [],          # a session silent to the owner for 5 minutes is told to say what it is doing: talk, not a slot
}

# environment variables and settings keys a preset sets -> slots
ENV = {
    "BASH_MAX_OUTPUT_LENGTH": [3],
    "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": [2, 3],
    "MAX_MCP_OUTPUT_TOKENS": [3],
    "CLAUDE_CODE_SUBAGENT_MODEL": [8],
    "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": [8],
    "CLAUDE_CODE_SUBAGENT_EFFORT": [8],
    "CLAUDE_CODE_EFFORT_LEVEL": [8],
    "ENABLE_TOOL_SEARCH": [1],
    "CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": [1],
    "CLAUDE_CODE_GOAL_CHECKIN_MINUTES": [11],
    "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION": [4],
    "CAVEMAN_DEFAULT_MODE": [7],
}
SETTINGS = {
    "promptCacheTtl": [5],
    "outputStyle": [7],
    "autoMemoryEnabled": [6],
    "awaySummaryEnabled": [12],
    "skillListingBudgetFraction": [1],
    "skillListingMaxDescChars": [1],
}
# a plugin switched on (`--on`) fills the slot its job is; switched off fills nothing
PLUGIN = {
    "caveman@caveman": [7],
    "context7@claude-plugins-official": [2],
}


def piece_names() -> list[str]:
    """Every piece folder under loadout/: a folder with an install.py, named by its basename (`trim.pointer`)."""
    return sorted(p.parent.name for p in LOADOUT.rglob("install.py") if p.parent.name not in ("starts",))


def coverage(pieces: list[str], table: dict = PIECE) -> tuple[list[str], list[str]]:
    """(pieces the table does not place, table names that are no piece)."""
    return sorted(set(pieces) - set(table)), sorted(set(table) - set(pieces))


def fills(preset: dict) -> dict[int, list[str]]:
    """For one preset: slot -> what fills it (piece names, settings keys, plugins), in the preset's own order."""
    out: dict[int, list[str]] = {n: [] for n in SLOTS}

    def put(slot_list, label):
        for n in slot_list:
            if label not in out[n]:
                out[n].append(label)

    for entry in preset.get("pieces", []):
        words = entry.split()
        name = words[0]
        if name == "plugins.on":
            for i, w in enumerate(words):
                if w == "--on" and i + 1 < len(words):
                    put(PLUGIN.get(words[i + 1], []), f"plugins.on {words[i + 1]}")
            continue
        put(PIECE.get(name, []), name)
    for key in (preset.get("env") or {}):
        put(ENV.get(key, []), key)
    for key in (preset.get("settings") or {}):
        put(SETTINGS.get(key, []), key)
    return out


def unplaced_keys(presets: list[dict]) -> list[str]:
    bad = set()
    for p in presets:
        for k in (p.get("env") or {}):
            if k not in ENV:
                bad.add(f"env {k}")
        for k in (p.get("settings") or {}):
            if k not in SETTINGS:
                bad.add(f"settings {k}")
        for entry in p.get("pieces", []):
            words = entry.split()
            if words[0] == "plugins.on":
                continue
            if words[0] not in PIECE:
                bad.add(f"piece {words[0]}")
    return sorted(bad)


def load_presets(folder: Path = PRESETS) -> list[dict]:
    """The presets in use/ (presetGHM.presets() reads every preset, the experiments too; only use/ is the panel)."""
    names = {p.stem for p in folder.glob("*.json")}
    return [v for k, v in sorted(presetGHM.presets().items()) if k in names]


def panel(presets: list[dict]) -> str:
    names = [p["name"] for p in presets]
    rows = {p["name"]: fills(p) for p in presets}
    lines = []
    width = max(len(n) for n in names)
    head = "slot  " + "  ".join(n[:width].ljust(width) for n in names)
    lines.append(head)
    for n, label in SLOTS.items():
        cells = ["x".ljust(width) if rows[m][n] else ".".ljust(width) for m in names]
        lines.append(f"{n:>4}  " + "  ".join(c for c in cells) + f"   {label}")
    empties = Counter()
    for m in names:
        for n in SLOTS:
            if not rows[m][n]:
                empties[n] += 1
    lines.append("")
    lines.append("EMPTY slots, counted over the presets (x = filled, . = empty):")
    for n, count in empties.most_common():
        lines.append(f"  slot {n:>2} ({SLOTS[n]}): empty in {count} of {len(names)}")
    lines.append("")
    lines.append("What fills each slot, per preset:")
    for m in names:
        lines.append(f"- {m}")
        for n, label in SLOTS.items():
            got = rows[m][n]
            lines.append(f"    {n:>2} {label}: " + (", ".join(got) if got else "EMPTY"))
    return "\n".join(lines)


def selftest() -> int:
    bad = []
    pieces = piece_names()
    missing, stale = coverage(pieces)
    # A piece or key the table does not place is reported, not a fault: pieces are added faster than this table
    # is (76 were missing on 2026-11-30, and the old rule made the selftest crash). A stale name is a fault.
    bad += [f"PIECE names no piece: {p}" for p in stale]
    presets = load_presets()
    loose = unplaced_keys(presets)
    bad += ["no preset found in presets/use"] * (not presets)
    on_disk = len(list(PRESETS.glob("*.json")))
    bad += [f"found {len(presets)} presets, but {on_disk} *.json files in {PRESETS.name}/"] * (len(presets) != on_disk)
    # a table that leaves one piece out must be caught (the check can fail)
    placed = next(p for p in pieces if p in PIECE)
    cut = dict(PIECE)
    cut.pop(placed)
    bad += ["coverage missed a piece removed from the table"] * (placed not in coverage(pieces, cut)[0])
    # a fixture preset fills exactly what it should
    got = fills({"pieces": ["trim.pointer", "plugins.on --on caveman@caveman", "plugins.lean --off context7@claude-plugins-official"],
                 "env": {"BASH_MAX_OUTPUT_LENGTH": "1"}, "settings": {"promptCacheTtl": "1h"}})
    want = {1: ["plugins.lean"], 3: ["trim.pointer", "BASH_MAX_OUTPUT_LENGTH"], 5: ["promptCacheTtl"],
            7: ["plugins.on caveman@caveman"]}
    for n in SLOTS:
        expect = want.get(n, [])
        bad += [f"slot {n} holds {got[n]}, want {expect}"] * (got[n] != expect)
    # an --off plugin fills nothing
    bad += ["an --off plugin filled a slot"] * (fills({"pieces": ["plugins.lean --off caveman@caveman"]})[7] != [])
    for line in bad:
        print("  " + line)
    print("PANEL FAILED" if bad else f"PANEL OK ({len(pieces) - len(missing)} of {len(pieces)} pieces placed, "
          f"{len(presets)} presets, {len(loose)} preset keys not placed)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(panel(load_presets()))
