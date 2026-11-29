---
name: abort-modes
description: Write and check a precomputed abort plan for every phase of a risky multi-step operation, the way crewed launches carry an abort mode per ascent phase - each phase needs a measurable abort trigger, a rollback action, the state after abort and a point-of-no-return marker; the checker FAILs missing fields, vague triggers, rollbacks that depend on a later phase and plans with no point of no return, and renders a one-screen table from JSON or a markdown table. Use this whenever Max is about to run a merge wave, a migration, a scheduled-task re-registration, a data rebuild, a branch delete or any operation where a half-finished state hurts. Pairs with land-a-change, write-ahead-log and landing-inbox.
---

# abort-modes

Method: **launch abort modes**. Crewed vehicles fly with an abort plan worked out in advance for every phase of ascent. The Space Shuttle's RTLS, TAL, ATO and AOA (from memory - verify) were each valid only inside their own window. Each had a measurable trigger (an engine out, velocity below a line), a known procedure and a known end state. The crew knew when a mode stopped being available. Nobody improvises an abort at Mach 3. The same holds for a merge wave or a migration: decide before you start what you will watch, what you will do, and where you stop being able to undo.

Each phase must carry:

| field | meaning |
|---|---|
| `abort_trigger` | an OBSERVABLE condition, such as an exit code != 0, a sha mismatch, row count < N or a selftest FAIL |
| `rollback` | the action that undoes this phase, using only this phase or earlier ones |
| `state_after_abort` | what the world looks like after the rollback |
| `point_of_no_return` | true on the phase after which a full rollback is gone (later aborts are forward-fixes) |

## The tool (ships with this skill)

`abort_modes.py`, pure stdlib, selftest 8/8 in under 1 s:

```
python abort_modes.py check plan.json     # or plan.md; prints the table + FAIL/WARN lines, exit 1 on FAIL
from abort_modes import check, render, parse_markdown, load
```

- FAIL cases: a missing field, a duplicate or empty phase name, a trigger with no number, comparison or named observable ("if something goes wrong" fails), a rollback that names a LATER phase (in its text or in `rollback_depends_on`) or an unknown one, and no phase marked point of no return (set plan-level `"no_point_of_no_return": true` if everything really is reversible).
- WARN cases: a trigger that is measurable but still reads vague, more than one point of no return, or a point of no return at phase 1.
- Markdown form: a table with columns `phase | trigger | rollback | state after abort | ponr` (plus an optional `depends`). `ponr` is yes/no.
- `render()` fits in 118 columns and draws a `POINT OF NO RETURN after phase N` rule across the table.
- The selftest uses a 4-phase merge-wave plan (snapshot, merge, push, delete branches). The clean plan passes, and planted defects (a missing rollback, a vague trigger, a later-phase dependency, no PONR, a duplicate name, text with no table) are each caught.

## Uses and limits

- Write the plan before phase 1. Run `check` and fix every FAIL before you start. During the run, watch the triggers, not your gut.
- The vagueness test is lexical: it looks for a number, a comparison or a named observable. It cannot tell whether the observable is actually wired to anything. Pair it with built-not-wired and test-a-condition.
- The later-phase check catches dependencies that are named. A rollback that silently needs a backup taken later won't be seen, so list it in `rollback_depends_on`.
- It checks the plan, not the world. Rehearse the rollback once (on a clone) for any phase before the point of no return.
