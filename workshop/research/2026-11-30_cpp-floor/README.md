# A C++ floor for the plugin hooks: proof with three guards (2026-11-30)

Asked by Max: "lets make a much better floor out of C++ ... depending on how well we can get it to compile".
The question: can a native program give the same answers as the Python hooks, faster, and build for every system?

## What

| File | What |
|---|---|
| `ghm_guard.cpp` | mainpush.refuse, envdump.refuse and bigwrite.cap in one program. C++17, standard library only, one file, its own JSON reader |
| `compare.py` | builds it, runs it and the three Python guards on the same 35 events, then times both |

Run: `python -B workshop/research/2026-11-30_cpp-floor/compare.py` (needs g++ or clang++).

## Results

| Measure | Python (as the plugin runs it) | C++ |
|---|---|---|
| Same answer on 35 events (18 denied) | - | 35 of 35, 0 mismatches |
| Time an event, every guard that fits | 85-91 ms | 3.5-4.2 ms (most of it is `git`, run by mainpush) |
| Builds for Linux x86-64 | - | g++ and clang++ with `-Wall -Wextra`: no warning, 215 KB |
| Builds for Windows x86-64 | - | MinGW cross-compile, `-static`: no warning, 2.6 MB `.exe`. Not run: no Windows here |
| macOS, ARM | - | not tried: needs a Mac or a CI runner |

Tokens saved: 0. The program's answer is the same text as Python's; only the time changes.

## What it means

1. It works: same answers, about 22 times faster per tool call for these guards.
2. The gain per tool call is about 0.08 seconds. Claude Code runs a tool call's hooks at once, so the wall-clock
   saving is near the slowest hook's time, not the sum.
3. The cost is building: one binary per system (Windows, macOS, Linux; x86-64 and ARM), built by CI, and kept in
   step with the Python files. Unsigned binaries warn on Windows (SmartScreen) and macOS (Gatekeeper).

## Next, if Max says go

1. CI (GitHub Actions) builds `ghm_guard` for 6 targets and runs `compare.py` on each.
2. `run.sh` runs the binary for the guards it holds when one fits this system; Python stays the fallback.
3. Port the hot PreToolUse guards next (12 in ghm-guard), one at a time, each kept only when `compare.py`
   shows 0 mismatches.
