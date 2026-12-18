# 2026-12-17 start layers: which start context is best, measured live

**Start layer** (new term, Max 2026-12-17): a small add-on to a session's start context that stacks on any preset.
Written `PRESET:layer:layer` (e.g. `bare:slim:noagent:ledger`). `hybrids.py` applies one to a folder.
Not a "stackable" (that word already means anything a stack can name) and not a piece (no installer).

| Layer | What it adds or removes at start |
|---|---|
| `slim` | denies the rarely used tools lean-bone denies (Workflow, SendUserFile, Artifact, Skill, ...); keeps Agent |
| `noagent` | denies Agent/Task too (no subagents) |
| `ledger` | rulings go word for word to `.claude/LEDGER.md`, shown at every session start |
| `recap` | git log -8 and git status at start |
| `atlas` | a map of the repo's files and top-level defs at start |
| `proof` | one line: reproduce red before editing, green after |
| `brief` | the four working lines (find first, line ranges, batch, claim only evidence) |
| `skel` / `skelkeep` | Skeleton output style without / with the built-in coding instructions |

Benches here: `startctx.py` (first-request tokens), `heldout/` (tally: 2-session and 3-session exams never seen by
any preset, hidden code graders, validated base 1/8 and 1/9, reference 8/8 and 9/9), `swe/` (SWE-bench Verified,
10 seeded instances, official Docker harness). Predictions: `PREREGISTERED.md`. Results: `RESULTS.md` when done.
Paths in the scripts point at the session scratchpad that ran them; change `HERE`/paths to rerun.
