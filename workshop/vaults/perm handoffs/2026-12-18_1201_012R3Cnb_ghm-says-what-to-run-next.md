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
2. `loadout/doctorGHM.py` `board()` and `MEND` / `remedy()`.
3. `loadout/ghmGHM.py` `standing()`, `status()`, `fix()`, `go()`, `tune()`, `commands()`.

## Where the work stands

Done, each with its proof (all on the PR's branch; `VERIFY OK (5 proofs)`, surface 38 commands, on the merged tree):

| What | Proof |
|---|---|
| doctor and rtk_guard read the switchboard's slots (11 false `not run`, a false `RTK IS OFF`) | `doctorGHM.py --selftest` 65 cases; `rtk_guard.py --selftest`; `ghm doctor .` ALIVE |
| bare `ghm`: state, faults, `next:` | surface 34-bare-here; `ghmGHM.py --selftest` |
| `ghm fix [--plan]` | surface 35, 36; selftest deletes a hook file and fix puts it back |
| `ghm go [--plan]` (fit, then apply, no question) | surface 37; run by hand in a throwaway folder: `STACK OK knowing`, then the undo line |
| `ghm api here`, `ghm api commands` | surface 38-api-here; selftest |
| MCP `ghm_here` first, read-only doors to the new commands | `apps/mcp/ghm_mcp.py --selftest` |
| `ghm clinic` plain names, `--names`, `--only` takes either | `chainGHM.py --selftest` |
| `ghm tune [--json]` (hook rent joined to slots; ranks only) | selftest of `tuned()`; run by hand here |
| `ghm agents` (door to `mirror.agents`) | run by hand here |

Master fixed the same doctor fault the same day (`switchboard_commands()`, 5f4e1986). The merge kept one reader,
`board()`: it also feeds the RTK, herdr, graph and broken-path checks, ignores a board the settings no longer run,
and counts a slot switched off as wired (off is the owner's choice; its file must stay to switch back on).
`switchboard_commands()` is gone; the LEDGER row and the epic-newton handoff still name it.

## Open

1. Help generated from `CONTRACT.md`, and `--json` on every command. `ghm api commands` is the first half.
2. `ghm fix` at session start: the doctor's start hook still only reports (its line now names `ghm fix`). Wiring a
   hook is Max's decision.
3. A preset-only workspace (no `config/stack.txt`) gets only the doctor's own repairs from `ghm fix`.
4. Guards for agents other than Claude: nothing new is enforced. `ghm agents` prints the rules; `mainpush` has a
   git hook; the other guards read Claude hook events only.
5. `ghm tune` sets no threshold: nothing measured says what a hook's output is worth.
6. `.claude/preset.txt` turned up modified in the worktree after the merge of master: `GHM_START` added to its
   first list. No edit of this session wrote it (a hook or a preset apply did; which one was not traced). Not this
   PR's; left uncommitted.

## Do not

- Do not add a second switchboard reader to the doctor: `board()` is the one.
- Do not make `ghm agents` write `AGENTS.md`: rules.base forbids a session writing a rule file.
