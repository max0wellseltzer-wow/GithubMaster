# ghm-find

[![ci](https://github.com/max0wellseltzer-wow/ghm-find/actions/workflows/ci.yml/badge.svg)](https://github.com/max0wellseltzer-wow/ghm-find/actions/workflows/ci.yml) ![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

GithubMaster's finders as hooks in any repo: a reread, a repeated search or a big whole-file read costs one line, not the file; a question already answered, an error already fixed, the files that change together and the files touched last come back on their own.

No fixed context cost: every part is a hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to say. Standard-library Python 3 only; no network.

## Install

In Claude Code, type these two commands, one after the other:

    /plugin marketplace add max0wellseltzer-wow/ghm-find
    /plugin install ghm-find@ghm-find

Then start a new session: the hooks are on.

Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no working Python, the first session says how to install it, and the hooks stay off.

## What it does

| Hook | When | What |
|---|---|---|
| reads.once | after a tool, at start, before a compaction | A file read again, unchanged, in the same context: one line instead of the whole file |
| reads.search | after a tool, at start, before a compaction | A Glob or Grep asked again, with the same answer, in the same context: one line instead of the list |
| reads.outline | before a tool | A whole read of a big file (over 400 lines) is answered with its outline and line ranges, and one over 200 KB with |
| recall.again | at each prompt | Asked before: a session whose first prompt an earlier session here already answered is handed that answer |
| recall.ledger | after a tool, at start | After a compaction or a /clear, tell the session which files it already read and edited, so it does not pay to learn them again |
| memory.errors | after a tool, after a failed tool | The error atlas: an error this repo's sessions already fixed comes back with what fixed it |
| coupling.git | after a tool | Editing a file names the files that usually change with it in git history |
| recent.files | at start | A new session is shown the files touched last, and how long ago |

Each script's docstring is its documentation; each runs `python <script> --selftest`.

## Fast mode (automatic)

When your machine has a C++ compiler (`c++`, `g++` or `clang++`), the first session builds `ghm`, a native program, in the background. 6 of these hooks are in it; each then runs in about 6 ms in place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See `loadout/plugins/native/README.md`.

## Data

The hooks read the event Claude Code gives them, the repo and, for some, the session's transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no hook uses the network.

## License

MIT. See `LICENSE`.
