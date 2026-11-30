# ghm-lean

Hooks for Claude Code that save tokens and catch mistakes in any repo. No fixed context cost: every part is a
hook, run by Claude Code on your machine; a hook adds text to the session only when it has something to say. Standard-library Python 3 only; no network.

## Install

    /plugin install ghm-lean --marketplace max0wellseltzer-wow/ghm-lean

Needs Python 3.9 or newer (found as `python3`, `python` or `py -3`; the Windows Store stub is skipped) and `git`. Works on Windows (in Git Bash, which Claude Code runs hooks in), macOS and Linux. With no working Python, the first session says how to install it, and the hooks stay off.

## What it does

| Hook | When | What |
|---|---|---|
| trim.pointer | after a long shell command | the session reads the head and tail; the whole output is kept in a file it can grep |
| trim.predict | after a shell command ending in `# expect: <text>` | when the output holds the text, the session reads "as predicted", not the output |
| packet.state | at stop and start | a short state packet of the task, so a `/clear` resumes without rereading |
| compact.base | before and after a compaction | what a compaction would drop (uncommitted files, open questions) is kept |
| cache.keep | before a model switch | asks first when the switch would throw away a warm prompt cache |
| tests.autotest | after a `.py` edit | the repo's tests run; a short result arrives in the same turn |
| tests.syntax | after an edit | a file left unparsable is named in the same turn |
| recall.absent | after a search or read finds nothing | the next session is told what is not there, so it does not look again |
| watch.swallowed | at start | the hooks that failed in silence since the last session |
| watch.selfmood | at stop | a session that keeps apologizing is told to change approach instead |
| claims.files | at stop | "I created `x`" when `x` does not exist is sent back |
| claims.tests | at stop | "tests pass" with no test run since the last edit is sent back |
| rescue.reflog | after a destructive git or shell command | the one command that gets the work back |

Each script's docstring is its documentation; each runs `python <script> --selftest`.

## Data

The hooks read the session's transcript and the repo, and write small state files in the repo's git folder
(`.git/`). Nothing leaves your machine.

## License

MIT. See `LICENSE`.
