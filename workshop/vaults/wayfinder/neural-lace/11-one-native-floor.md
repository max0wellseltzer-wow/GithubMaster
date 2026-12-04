type: research
status: open
blocked-by: none

## Question

Should the lace keep its own native program (route.nerve, Rust) beside the plugins' native floor (loadout/plugins/native, C++), or should the two become one?

Answered by Max's choice between the three options below, after one measurement: does his own PC have a C++
compiler, `rustc`, both or neither (`sh loadout/plugins/run.sh --native` prints the plugins' program when it was
built; `rustc --version` answers for Rust). Made 2026-12-04 by makeGHM.py.

## Why this ticket exists

Ticket 07 built `route.nerve` in Rust and never named `loadout/plugins/native/`, which was already in the repo
(commit f289a5f8, 2026-11-30): one C++17 program, `ghm`, that holds ports of the plugins' hooks, built in the
background at session start by `loadout/plugins/run.sh`, proven by `parity.py`. That was a find-before-build miss.
The two are not the same thing, but they overlap, and nobody chose to have two:

| | `loadout/plugins/native` (`ghm`) | `route.nerve` (`lace-nerve`) |
|---|---|---|
| Language, compiler | C++17, `c++`/`g++`/`clang++` | Rust, `rustc`, no `unsafe` |
| Serves | hooks of the plugins (through `run.sh`) | one workspace hook: the prompt hook of `route.reflex` |
| What it does | runs the whole hook natively (a full port) | proves the Python hook would do nothing, else hands the prompt to it |
| Its promise | same answer and state as the Python script on parity's events; five known differences listed | silent ONLY when Python would print nothing and change no file; anything it cannot prove goes to Python |
| Proof | `parity.py`, twin repos | `nerve.py --selftest`: 877 events in twin repos (every hand-off reason an event can cause is reached, counted by machine), 21,074 damaged JSON lines, planted bugs (ticket 07 has the count) |
| Measured (cloud container) | about 6 ms against 45 ms | about 1.7 ms against 59 ms on a quiet machine |
| Built | at session start, in the background, kept by the hash of its sources | by `install.py`, into `.claude/hooks/`, untracked |
| With no compiler | Python runs | Python runs |

Shared ground that is written twice: a JSON reader, finding the repo and its git folder, and the list of
machine-delivered prompt tags (`hookkit.hpp` and `nerve.rs` each copy it from `kits/hookkit.py`).

## Options

1. Keep both (what stands today). Cost: two compilers to have, two JSON readers to keep right. Gain: nothing to
   redo; the lace keeps the stricter promise and Rust's memory safety for bytes a stranger typed.
2. Move `route.nerve` into `ghm` as a C++ hook with a "hand off to Python" exit, proven by the same 877 events
   (`nerve.py`'s selftest tests the program, not the language, so it can judge a port). Cost: about 750 lines
   rewritten and re-attacked; C++ gives up the memory-safety argument. Gain: one compiler, one build path
   (`run.sh` builds at session start; `install.py` builds only when someone installs).
3. Keep Rust for `route.nerve` but take `run.sh`'s way of building (at session start, by source hash), so a
   workspace gets the program without a second install step.

Not measured: which compilers Max's Windows PC has. `plugins/native/README.md` says most Windows machines have
none; then both layers run as Python there and this question changes nothing until one is installed.
