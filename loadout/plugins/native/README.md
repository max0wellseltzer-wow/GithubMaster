# native: the plugin hooks in C++

One program, `ghm`, holds C++ ports of the plugins' hook scripts. A hook it holds runs in about 6 ms; as Python it
takes about 45 ms (the cost is mostly starting Python). The Python script stays the rule: a port must give the
same answer and leave the same state, and `parity.py` proves it. Standard library only, C++17, no binaries in git.

## Files

| File | What |
|---|---|
| `hookkit.hpp` | what every port uses: a JSON reader and writer, `deny`/`context`, `git`, `root`/`home`/`load`/`save` (as `kits/hookkit.py`), shlex-style split, SHA-1 and SHA-256, the registry; `py::` is Python's `\w`, `\d`, `\s`, case folding, `str.lower()`, `strip()` and `split()` (tables in `guide.cpp`) |
| `ghm.cpp` | `main`: `ghm <name> [args] < event.json` runs one hook; `ghm --list` prints the names it holds |
| `guard.cpp` | ghm-guard's hooks but envdump_refuse and dry_switch (they read Python code with Python's `ast`) |
| `shell.cpp` | `kit::commands`: `hookkit.py`'s `commands()` (every simple command a shell line runs, through `bash -c`, `eval`, pipes into a shell, heredocs, wrappers), function for function, `posix`, its reader of PowerShell lines, and `typed`, mainpush_refuse's reading of the line as typed; mainpush_refuse reads with them |
| `find.cpp` | ghm-find's hooks |
| `guide.cpp` | ghm-guide's hooks but goal_line and shutdown_stub (they find their repo from the script's place), usage_window and price_tag (they read every transcript) |
| `lean.cpp` | ghm-lean's hottest hooks: watch_silence (PostToolUse, every tool call), trim_predict (every Bash call; it prints its SessionStart rule as plain text) and sweep_pycache (every Bash call; its case writes the tree left after each command into `.git` so parity compares what was deleted); the other lean hooks are Python still |
| `parity.py` | runs each port and its Python script on the same events in twin repos; compares answers and state, then times both. `--only a,b` runs some; `--exe` picks the program. `--fuzz [N] [--seed S]`: N changed events per hook (sizes, paths, odd types and text, env), answers, exit codes and state compared after each; the first disagreement per case is shrunk and printed; a hook must both answer and keep silent (or be named in `ONE_OUTCOME`). Ends `FUZZ OK` |
| `cases_<plugin>.py` | the parity events for that plugin's ports; a case whose script is absent is skipped |
| `cases_fuzz.py` | drifts a fuzz found (non-str prompt and cwd, lone surrogates, NUL paths, Unicode digits and letters, odd env numbers), each the shrunk event, kept as a fixed case |

## How it runs (nothing to set up)

1. At session start the plugins run `run.sh --check`. When this system has a C++ compiler (`c++`, `g++` or
   `clang++`; `CXX` picks another) and no build of these sources exists, it builds `ghm` in the background into
   `${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/<hash of the sources>/` and writes the file `current` there.
2. Each hook goes through `run.sh`. When `current` names the hook's script, `run.sh` runs `ghm <name>`;
   otherwise Python. Until a build is done, or with no compiler (most Windows machines), everything is Python.
3. A plugin update changes the sources, so the hash: Python runs until the new build is done.

Check it: `sh loadout/plugins/run.sh --native` prints the program and its hooks, or nothing.
Turn it off: `GHM_NATIVE=0` in the environment.

## Adding a port

1. Write `GHM_HOOK(<stem>) { ... }` in the plugin's `.cpp` (`<stem>` is the script's name without `.py`).
   Copy the Python logic line by line: same state file names and keys, same message text.
2. Add a case to `CASES` in `cases_<plugin>.py`: events that reach every branch, with a setup when state or a repo is
   needed. A port with no case fails parity.
   A hook that keeps no state goes in `STATELESS` too (parity.py): then every case of its Python selftest is given to
   the port, so a rule added in Python fails parity until the port has it.
3. Build and prove: `python -B loadout/plugins/native/parity.py`. It must end `PARITY OK`; then
   `... --exe <it> --fuzz 40 --only <stem>` must end `FUZZ OK` (each disagreement it finds: its event as a case).
   A change to `hookkit.py`'s `commands()` or `posix()`, or what they call, needs the same change in `shell.cpp`, and a
   command that reaches it in `PUSHES` or `POWER` (parity.py).
4. Build with warnings on for each compiler you have:
   `g++ -O2 -std=c++17 -Wall -Wextra -o ghm loadout/plugins/native/*.cpp` (also `clang++`, and
   `x86_64-w64-mingw32-g++ ... -static` for Windows).

A PowerShell line, or a Bash one that names pwsh or cmd, has no reader in C++: `python_answers()` (guard.cpp) hands the event back
to the Python script through `run.sh`, whose path `run.sh` gives in `GHM_RUN_SH`.

## Known differences from Python (none reached by parity's events)

- Text is bytes: a lowercase or `\d` outside ASCII (the error fingerprints of error_atlas, find's word matching) is
  not folded as Python does.
- `py::lower` gives a word's last capital sigma the usual small one, not the final one (breaker.trip's fingerprints).
- `shell.cpp`: `\N{NAME}` in an echo or `$'...'` is left as written; base64 with text after its `=` padding is read
  as Python 3.13.18 reads it (older Pythons stop at the padding); `$((` nested 900 deep is not read.
- breaker.trip: a transcript result whose `text` is a list or an object is read as its JSON, not Python's repr.
- On Windows, file times have whole seconds only (recent_files).
- A file with bytes that are not UTF-8 is hashed as is; Python first replaces them (loop.cycle).
- A state file whose JSON has the wrong shape: Python's hook fails silently, the port uses what it can read.
- A field that should be text but holds a list or an object that is not empty: Python reads its repr, the port
  nothing (or its JSON). A number's text is as JSON wrote it (`1.50`, Python `1.5`). The fuzz keeps to empty ones.
- A lone surrogate (JSON `\udxxx`) is kept as bytes ED A0..BF xx: so a file whose bytes are those is read as that
  surrogate, where Python reads three U+FFFD. On Windows a path with one is not checked as Python's ValueError.
- `GHM_BREAKER_AFTER` of digits that are not decimal (`²`): Python's hook fails (silent), the port uses 3. On
  Windows, env text outside the ANSI code page is not read as Python reads it.
- `save_point list|diff|restore` and `undo_edit list|restore` stay in Python: only the hook is ported.
