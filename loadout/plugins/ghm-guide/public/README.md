# ghm-guide

[![ci](https://github.com/max0wellseltzer-wow/ghm-guide/actions/workflows/ci.yml/badge.svg)](https://github.com/max0wellseltzer-wow/ghm-guide/actions/workflows/ci.yml) ![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

GithubMaster's session rhythm as hooks in any repo: numbered steps for how-to prompts, words explained, a frustrated owner noticed; one goal, a time box, savepoint nudges and usage warnings; and each session picks up where the last ended (new commits, new TODOs, a resume note, dated notes, the last prompts).

No fixed context cost: every part is a hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to say. Standard-library Python 3 only; no network.

## Install

In Claude Code, type these two commands, one after the other:

    /plugin marketplace add max0wellseltzer-wow/ghm-guide
    /plugin install ghm-guide@ghm-guide

Then start a new session: the hooks are on.

Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no working Python, the first session says how to install it, and the hooks stay off.

## What it does

| Hook | When | What |
|---|---|---|
| guide.steps | at each prompt | A prompt that asks how to do something gets told to answer in exact numbered steps |
| guide.terms | at each prompt | Words the README defines in its `/ Word / Means /` tables are explained when a prompt uses them |
| watch.mood | at each prompt | When the owner sounds frustrated or repeats a prompt, the session is told to stop, restate and change approach |
| goal.line | at each prompt, at start, before a compaction | Give each session one goal, said once when it is set and again after a compaction, never on every prompt |
| timebox.minutes | at each prompt, after a tool | `timebox: <minutes>` limits a session's time; after it, Claude is told to wrap up |
| breath.commit | at stop | After 8 turns with uncommitted changes and no commit, the session is told to commit a savepoint |
| budget.window | at each prompt | Tell a session, once, when this PC's five-hour usage window is near its own largest, and when it resets |
| budget.price | at each prompt | A price tag on a task before it starts: what like tasks cost this repo's sessions before, when that was a lot |
| watch.since | at stop, at start | A new session is told which commits arrived since the last session in this checkout ended, and their files |
| watch.todos | at start | A new session is told which TODO, FIXME, XXX or HACK lines the last 10 commits added |
| shutdown.stub | at end, before a compaction, at start | End every session with a ready-to-resume note, written by a hook, and show it to the next session once |
| capsule.date | at each prompt, at start | A prompt 'capsule: <YYYY-MM-DD> <message>' leaves a note that a later session is shown on or after that date |
| prompts.log | at each prompt, at start | Keeps the last 30 prompts, and after /clear or a compact reminds the session of the last three |
| owner.todo | at stop, at each prompt, at start | What a session asks the owner to do ("👉 YOU: ...") is kept and shown again |
| watch.merge | at stop, at each prompt | The owner is told, from code, when the session's PR can be merged, and what the merge ships |
| watch.ci | at start | At session start, why CI failed on HEAD, in one line, once per reason |

Each script's docstring is its documentation; each runs `python <script> --selftest`.

## Fast mode (automatic)

When your machine has a C++ compiler (`c++`, `g++` or `clang++`), the first session builds `ghm`, a native program, in the background. 9 of these hooks are in it; each then runs in about 6 ms in place of about 45 ms for Python, with the same answers: `loadout/plugins/native/parity.py` proves it, in CI on Linux, macOS and Windows. With no compiler, or until the build is done, every hook runs as Python. `sh loadout/plugins/run.sh --native` shows what is native; `GHM_NATIVE=0` turns it off. See `loadout/plugins/native/README.md`.

## Data

The hooks read the event Claude Code gives them, the repo and, for some, the session's transcript. They keep small state files in the repo's git folder (`.git/`) or the system's temp folder, and the native program in `~/.cache/ghm` (or the plugin's data folder). Nothing leaves your machine: no hook uses the network.

## License

MIT. See `LICENSE`.
