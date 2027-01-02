# ghm-lean

[![ci](https://github.com/max0wellseltzer-wow/ghm-lean/actions/workflows/ci.yml/badge.svg)](https://github.com/max0wellseltzer-wow/ghm-lean/actions/workflows/ci.yml) ![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

GithubMaster's savers and catches as hooks in any repo: shorter output, a state packet and compaction that keep the work, a warm cache, tests without a turn, what was not found, and the orbit checks (swallowed hook errors, apology loops, claimed files, unbacked test claims, the way back after a destructive command, a question left unanswered, a long silence, stray __pycache__).

No fixed context cost: every part is a hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to say. Standard-library Python 3 only; no network.

## Install

In Claude Code, type these two commands, one after the other:

    /plugin marketplace add max0wellseltzer-wow/ghm-lean
    /plugin install ghm-lean@ghm-lean

Then start a new session: the hooks are on.

Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no working Python, the first session says how to install it, and the hooks stay off.

## What it does

| Hook | When | What |
|---|---|---|
| trim.pointer | after a tool, after a failed tool | Keep a long shell output out of the session: head, tail and a path instead of the whole text |
| trim.predict | after a tool, at start | Dead reckoning: a command ending in `# expect: <text>` that gets it reaches the session as "as predicted" |
| packet.state | at stop, at end, at start | The state packet: where the work stands, written by code at every reply's end, given back after a /clear |
| compact.base | before a compaction, at start, PostCompact | Make a long session's summary keep what matters: the owner's rulings in their own words, open questions, unfinished files |
| cache.keep | before a /model switch | Have /model ask, with the cost, before a mid-session switch empties a warm prompt cache |
| cache.freeze | before a tool | Have a session well under way ask before it edits a file its prompt prefix is made of (settings, CLAUDE.md, skills) |
| tests.autotest | after a tool | Run a repo's tests after every .py edit and hand the session the short result, so it needs no turn of its own |
| tests.syntax | after a tool | A file an edit left unparsable (Python, JSON, TOML, JavaScript, shell) or holding a conflict marker is said in the edit's own turn |
| recall.absent | after a tool, after a failed tool, at start | Negative space: what sessions searched for here and did not find, told to the next one at its start |
| watch.swallowed | at start | At session start, the hooks whose errors hookkit swallowed since the last start are named in one line |
| watch.selfmood | at stop | A session whose last replies keep apologizing or agreeing is sent back once to change approach instead |
| claims.files | at stop, SubagentStop, before a tool | "I created `x`" is not said about a file that does not exist, and a file |
| claims.tests | at stop, SubagentStop, before a tool | "tests pass" is not said without a test run after the last edit |
| rescue.reflog | after a tool | After a Bash command that throws work away (reset --hard, branch -D, stash drop, rm -rf...), the way back is said |
| claims.answers | at stop | A question the owner asked this turn is not left unanswered |
| watch.silence | after a tool | After 5 silent minutes the session tells the owner what it is doing |
| sweep.pycache | after a tool | After a command runs Python, the __pycache__ it left is removed |
| tests.flaky | after a failed tool | A failed test run is run once more; passing then, it is called flaky |
| sweep.hookfiles | at stop, at start | Files hooks write under .claude/ stop showing in `git status` |
| docs.commands | after a tool | A command written in a .md file is checked when the file is written |

Each script's docstring is its documentation; each runs `python <script> --selftest`.

## Fast mode (automatic)

When your machine has a C++ compiler (`c++`, `g++` or `clang++`), the first session builds `ghm`, a native program, in the background. 3 of these hooks are in it; each then runs in about 6 ms in place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See `loadout/plugins/native/README.md`.

## Data

The hooks read the event Claude Code gives them, the repo and, for some, the session's transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no hook uses the network.

## License

MIT. See `LICENSE`.
