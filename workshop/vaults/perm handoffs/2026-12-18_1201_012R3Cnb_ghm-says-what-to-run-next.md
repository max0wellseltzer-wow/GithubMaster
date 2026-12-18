---
date: 2026-12-18 12:01
session: session_012R3CnbRTF24vAz1RZ5cJB5
repo: /home/user/GithubMaster
branch: claude/friendly-albattani-2i0fwx (PR #443, draft, not merged)
head: 24259d28 Merge remote-tracking branch 'origin/master' into waves
started: by hand, before the session was archived.
---
Next: Max reads PR #443 and merges it or says what to change; then the open rows below, in order.

## First commands

1. `python -B loadout/ghmGHM.py` : the folder's state and `next:`. Stop if it prints the old menu (the PR is not in).
2. `python -B workshop/bench/verifyGHM.py` : must print `VERIFY OK`.
3. `python -B loadout/ghmGHM.py api commands` : the contract's rows as JSON, the base for the open row "help from the contract".

# Handoff: ghm ends every report at a command; three waves on PR #443

## Goal, in Max's words

"think a little more intelligently about what GHM does and how we can improve and expand what it does in ways that
are beyond easy to use for human users and AI of all kinds alike." Then: "do it", "then do the rest in waves".

## Read first

1. `CONTRACT.md` rows `ghm` (nothing after it), `ghm fix`, `ghm go`, `ghm tune`, `ghm agents`, `ghm api here`.
2. `loadout/doctorGHM.py` `MEND` / `remedy()`.
3. `loadout/ghmGHM.py` `standing()`, `status()`, `fix()`, `go()`, `tune()`, `commands()`.

## Where the work stands

Done, each with its proof (all on the PR's branch; `VERIFY OK (5 proofs)`, surface 38 commands, on the merged tree):

| What | Proof |
|---|---|
| the doctor ends at a command: `MEND`, `remedy()`, `next:` (the switchboard reading is master's, see below) | `doctorGHM.py --selftest` 65 cases; `ghm doctor .` ALIVE; surface 07 |
| bare `ghm`: state, faults, `next:` | surface 34-bare-here; `ghmGHM.py --selftest` |
| `ghm fix [--plan]` | surface 35, 36; selftest deletes a hook file and fix puts it back |
| `ghm go [--plan]` (fit, then apply, no question) | surface 37; run by hand in a throwaway folder: `STACK OK knowing`, then the undo line |
| `ghm api here`, `ghm api commands` | surface 38-api-here; selftest |
| MCP `ghm_here` first, read-only doors to the new commands | `apps/mcp/ghm_mcp.py --selftest` |
| `ghm clinic` plain names, `--names`, `--only` takes either | `chainGHM.py --selftest` |
| `ghm tune [--json]` (hook rent joined to slots; ranks only) | selftest of `tuned()`; run by hand here |
| `ghm agents` (door to `mirror.agents`) | run by hand here |

Master fixed the same doctor and RTK fault twice the same day (5f4e1986, then e9a78151: `switchboard_commands()`,
`through_board()`, rtk_guard's `boarded()`). The second merge of master took master's code for all of it and dropped
this branch's reader and its selftest cases. What this branch still adds to the doctor is `MEND`, `remedy()`, the
`ghm fix` words in the start report, and the `next:` line.

## Open

1. Done since: `ghm help <command>` prints that command's rows of `CONTRACT.md` (surface 39); `ghm --json <command...>`
   wraps any command that ends in one JSON with `ok`, `exit`, `verdict` (surface 40). Bare `ghm help` is still the
   docstring in `ghmGHM.py`, not built from the contract.
2. `ghm fix` at session start: turned down (`.claude/state/rejected.jsonl`). It re-applies the stack, which writes
   settings with nobody watching; the doctor's start repairs mend copies and twins, and its report names `ghm fix`.
3. A preset-only workspace (no `config/stack.txt`) gets only the doctor's own repairs from `ghm fix`.
4. Guards for agents other than Claude: `ghm agents` now ends with the git hooks that refuse for every agent and
   says the rest is enforced in Claude Code only. No new guard was written: the guards read Claude hook events.
5. `ghm tune` sets no threshold: nothing measured says what a hook's output is worth.
6. Done since: `.claude/preset.txt` records `GHM_START`, which master's spark-long preset writes (f4a9151e).

## Do not

- Do not add another switchboard reader to the doctor: master's `through_board()` and `switchboard_commands()` are there.
- Do not make `ghm agents` write `AGENTS.md`: rules.base forbids a session writing a rule file.

## Master was red on 2026-12-18; fixed on this branch

- Checkup `proof`: triage 36b574c8 left `full`/`max` as "drops" and a cloud run wrote `needs-deck` over stack deck's
  measured row. `benchGHM.py`: `carried()` knows `graph_map.py` runs `graph_fresh.py`'s start check; a row measured
  where the program was installed is kept (`measured_stays`). PR 441 fixes the same two things its own way
  (`TAKEN_OVER`, `proven_elsewhere`): whichever merges second takes the other's `benchGHM.py` and `STACKS.md`.
- `native hooks`: `read_once.py` gained a diff answer and stored text; the C++ port did not. The port is removed
  (`find.cpp`, `cases_find.py`), Python runs it. `parity.py` ends `PARITY OK`, `--fuzz 20 --seed 1` ends `FUZZ OK`.
- `doctorGHM.untwin()` reads switchboard slots, so `ghm fix` takes twins out of `settings.local.json`.
