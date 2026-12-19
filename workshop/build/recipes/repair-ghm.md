# Recipe: repair GithubMaster when it tangles

**Use it:** GHM stops working well: a piece is missing or stale, memory or handoffs stop carrying over, or sessions
spend more than they used to. Also once a week, before a tangle grows.
**Why:** a repair made inside the session that tangled things carries its confusion with it. Each block below runs
tools that already exist (the doctor, the clinic's clinicians, `usage`, `pulse`) as one button, so finding the cause
costs one command and no reading.

## The blocks (chain starters in `loadout/chainGHM.py`)

| Symptom | Button | Runs |
|---|---|---|
| something is wrong, cause unknown | `ghm chain run triage <ws>` | doctor, clinic, usage --week |
| a piece is missing or stale (the doctor says so) | `ghm chain run rebuild <ws>` | ready --install-tools, apply, doctor |
| memory or handoffs stopped carrying over | `ghm chain run memory-check <ws>` | clinic --only coroner,hospitalist,somnologist |
| usage or tokens leaking | `ghm chain run token-check <ws>` | clinic --only pulmonologist,acupuncturist,optometrist, pulse, usage --week |

Exit code 0 means ok, 1 means findings, 2 means a step could not run.

## Steps

1. **Triage.** `ghm chain run triage <ws>`. If the cause is plain, run the matching block in the table.
2. **Stabilize.** Do not repair in the tangled session. Write what you found in a handoff (`handoff-note.md`), and
   push any work worth keeping to its own branch.
3. **Rebuild in a fresh session.** Open it with one line: `goal: <the one fix> | done: <the command that proves it>`.
   Use one branch for each repair. Run `rebuild` when a piece is missing; otherwise make the smallest fix for the
   one finding.
4. **Prove.** `python -B workshop/bench/verifyGHM.py` must print `VERIFY OK`, and the block that found the fault now
   comes back clear. verifyGHM is not a chain step: `ghm run` would open the bench, lab and flow runners to every
   button and to the phone.
5. **Record.** `python .claude/hooks/memory.py add failures "<what broke>" --body "<cause; how it was caught; the fix>"`,
   so the next session sees it at its start. If an idea was turned down, `python .claude/hooks/rejected.py add`.

## Real example

2026-12-18: the start-of-session doctor said the code graph was stale. `memory-check` came back clear;
`token-check` found 12 files too tall for one Read (the optometrist). `verifyGHM` printed VERIFY OK.
