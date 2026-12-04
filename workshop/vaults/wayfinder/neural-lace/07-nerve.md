type: spec
status: open
blocked-by: 2

## Question

Does a native first layer answer 'nothing to do' for a prompt in about a millisecond, and never differ from the Python hook it guards?

Answered by two things the piece's selftest prints: the differential count (events where the native layer stayed
silent and the Python hook would not have: must be 0) and the median milliseconds of each path on this machine.
Measured before building, 2026-12-04, cloud container, 40 runs each: the Python reflex hook takes 49.8 ms on a
prompt that matches nothing (54.8 ms on a hit); `python -S -c pass` 9.0 ms; `/bin/true` 1.2 ms. So about 40 ms of
every prompt is spent finding out there is nothing to do.

## Spec (the piece to build: `route.nerve`, in the folder `loadout/kits/find/route/`; files `nerve.rs`, `nerve.py`, `install.py`)

Make it with `python -B workshop/build/makeGHM.py piece kits/find/route/<the piece name> "<one sentence>"`, then add
`nerve.rs` by hand. It needs `route.reflex` (its installer copies `reflex.py` beside it, the way `index.sessions`
reaches `index.trigram`) and it is wired INSTEAD of `route.reflex`, never beside it: one UserPromptSubmit command.

Why native: Max, 2026-12-04: "the neural lace is made at least partially out of lower level code languages if not
system languages because we need close access (we need to hand shake the hardware to actually come anywhere close to
our goals for the neural lace". This is the lace's first layer on the machine: it talks to the operating system
directly (file sizes and times, the tail of a file by seek, the clock, starting a process) and decides before any
interpreter starts. It saves milliseconds, not tokens; the tokens are saved by what the layers above it decide, and
a layer this cheap can later sit on every tool call (400 of 464 tool calls in the measured session were Bash).

The one rule (this is the whole safety argument, keep it this small): the native program never answers a prompt
itself. For each event it does exactly one of two things:
  (a) exits 0 and prints nothing, ONLY when it has shown that the Python hook would print nothing AND change no
      file (no marker cleared, no ledger line); or
  (b) starts `python -S -B <nerve.py beside it> --hook` with the same bytes on stdin and passes its stdout, stderr
      and exit code through unchanged. `nerve.py --hook` recompiles the table when it is stale, then calls
      `reflex.reply` (the same function the Python hook runs).
When in any doubt, (b). So the worst a bug in the fast path can do is cost 50 ms; it cannot change an answer unless
it is silent when Python would speak, and the selftest hunts exactly that.

- `nerve.rs`: one file, Rust standard library only, built with `rustc -O` (no cargo, no crates). Rust and not C
  because it parses bytes a stranger typed (the prompt) and must not be the lace's memory-safety hole; the repo
  already builds Rust (`apps/desktop/src-tauri/`). No `unsafe`.
- It may stay silent only when ALL hold; read the final `reflex.py` and derive each from its code, do not
  trust this list over the code: the event parses as a JSON object with a string `prompt`; the prompt is pure ASCII
  (any byte over 127: defer, Python's lowercasing and Rust's differ on some letters); the prompt, squashed exactly
  as `reflex.squash` squashes ASCII (Python's `str.split()` also splits on bytes 28 to 31 and 11, 12), is
  not one of the compiled phrases; the idle-toll marker file is absent; and the idle toll cannot fire (derive the
  cheapest sufficient test from `reflex.toll`; reading the last 256 KB of the transcript is allowed, a file
  that is missing or unreadable is whatever the Python treats it as).
- The compiled table: `lace-nerve.tab` in the git folder (per worktree, never tracked), written by
  `nerve.py compile`: line 1 is the size and modification time of `.claude/reflexes.json` as integers, then one
  squashed phrase per line, only from rows the Python loader accepts. The native program compares line 1 with the
  live file; any mismatch, a missing table or a missing reflexes file whose default would be used: defer.
- Where the built program goes: `.claude/hooks/lace-nerve` (`lace-nerve.exe` on Windows), listed in the git
  folder's `info/exclude` by the installer so it is never tracked: it is built per machine. `install.py` builds it
  when `rustc` is on PATH and says in one line which path it wired; with no `rustc` it wires the Python hook alone.
- Wiring: ONE UserPromptSubmit command that runs the native program when it is there and executable and
  `python -S -B .../nerve.py --hook` when it is not (the tracked settings file is shared by machines that have the
  program and machines that do not). If `settings_merge` cannot express that command, report BLOCKED with the exact
  limit; do not hand-edit settings and do not edit `settings_merge` beyond a small, tested addition.
- `LACE_NERVE_TRACE=1` makes the native program write one word to stderr, `silent` or `defer:<reason>`.

Selftest (`nerve.py --selftest`, last line `route.nerve OK` or `route.nerve FAILED`; every case must be able to FAIL,
check by breaking the code once and say which break made which case fail). With no `rustc`: print
`route.nerve OK (python path only: no rustc)` after testing the Python path, never a false native claim.
  1. Differential, at least 2,000 events built from a fixed seed in two twin throwaway repos (one answered by the
     native program, one by `reflex.py --hook`): every phrase; phrases with trailing marks and `please`;
     `claude:` prefixes; prompts that only start with a phrase; non-ASCII; tabs, newlines and bytes 11, 12, 28 to 31
     between words; 100,000-character prompts; not JSON; a JSON list; a missing or non-string `prompt`; each toll
     state (no transcript, fresh, idle and big, idle and small, marker present); a stale table; a missing table.
     For each: stdout bytes equal, exit code equal, and the state files (marker, ledger) equal afterwards.
  2. The fast path is real: over 300 ordinary prompts with a fresh transcript, at least 95% trace `silent`.
     (Without this a program that always defers passes case 1.)
  3. A prompt that matches a phrase is never `silent` (plant one; break the phrase lookup once to see it fail).
  4. Timing, printed, never asserted against a machine-specific number: median ms of 40 silent native runs, 40
     Python runs of the same event, and the ratio; assert only native < Python.
  5. The built program is not tracked: `git status --porcelain` in the throwaway repo does not list it.

Not in this ticket: answering `ask` on the synapse table natively, other hook events, a long-lived process that
watches files through the kernel. Each wants its own ticket once this one has a measured gain.
Made 2026-12-04 by makeGHM.py.
