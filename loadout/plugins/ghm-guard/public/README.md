# ghm-guard

[![ci](https://github.com/max0wellseltzer-wow/ghm-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/max0wellseltzer-wow/ghm-guard/actions/workflows/ci.yml) ![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

GithubMaster's guards as hooks in any repo: no push to main, no secret written or printed, no huge or binary write, no command failing the same way again and again, no slow command cut by its time limit, no edit going in circles; scope, dry and work-in-progress limits; and the way back (undo of any edit, a savepoint at every prompt, a warning when a deleted file is made again).

No fixed context cost: every part is a hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to say. Standard-library Python 3 only; no network.

## Install

In Claude Code, type these two commands, one after the other:

    /plugin marketplace add max0wellseltzer-wow/ghm-guard
    /plugin install ghm-guard@ghm-guard

Then start a new session: the hooks are on.

Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no working Python, the first session says how to install it, and the hooks stay off.

## What it does

| Hook | When | What |
|---|---|---|
| mainpush.refuse | before a tool | `git push` to main or master is refused |
| secrets.write | before a tool | A file edit that would put a secret in the repo is refused |
| envdump.refuse | before a tool | A shell command that would print secrets is refused |
| bigwrite.cap | before a tool | A Write of over 1 MB, or of binary content, is refused |
| breaker.trip | before a tool, after a failed tool, after a tool | Refuse a shell command that failed the same way three times running, until a file is edited or it is sent again |
| loop.cycle | before a tool, after a tool | Refuse, once, an edit that would put a file back a third time into content it already held: a session going in a circle |
| slow.background | before a tool, after a tool, after a failed tool | A command that took over 100 s before goes to the background |
| scope.path | at each prompt, before a tool | A prompt `scope: <path>` limits the session's edits to that path |
| dry.switch | at each prompt, before a tool | A read-only switch for the checkout, flipped by a file, ended by the owner |
| wip.cap | before a tool | Too many uncommitted files, no new file is touched |
| undo.edit | before a tool | Copies a file aside before every Write or Edit, so the owner can put the previous bytes back, and undo the undo |
| savepoint.prompt | at each prompt | Take a savepoint of the whole working tree at every prompt, kept in git under refs/savepoints/; any one can be put back |
| tombstone.names | before a tool | Warns, without refusing, when a Write recreates a file that git history shows was deleted |

Each script's docstring is its documentation; each runs `python <script> --selftest`.

## Fast mode (automatic)

When your machine has a C++ compiler (`c++`, `g++` or `clang++`), the first session builds `ghm`, a native program, in the background. 11 of these hooks are in it; each then runs in about 6 ms in place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See `loadout/plugins/native/README.md`.

## Data

The hooks read the event Claude Code gives them, the repo and, for some, the session's transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no hook uses the network.

## License

MIT. See `LICENSE`.
