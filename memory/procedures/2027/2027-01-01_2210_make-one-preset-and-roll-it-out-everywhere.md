---
type: procedures
date: 2027-01-01T22:10:00Z
generated: { by: claude-code, at: 2027-01-01T22:10:00Z }
verified:
sources:
  - workshop/research/2027-01-01_one-preset/README.md
  - loadout/presets/everywhereGHM.py
stale_after: 
files: 
---
# Make one preset from everything GHM has, and roll it out everywhere

Max, 2027-01-01: "literally everything in the session must become a permanent workflow usable by ghm". For GHM again, or
for any other repo with many parts, branches and sessions.

1. **Where the usage goes.** Read the transcripts for the days asked. Split by cache write, read, output; by context
   size; by session; by robot. Name what is not covered (other machines, cloud).
2. **What sessions really run.** `everywhereGHM.py status`, each repo's `.claude/preset.md`, and the date of
   `~/.githubmaster/home`. Do this first: on 2027-01-01 that copy was six days old and brain and deck still recorded
   old defaults, so new pieces had reached neither.
3. **Who is already on it.** Search live sessions and open branches for the same question before building.
4. **What exists.** Presets by measured number, then by predicted number. Branches and sister repos by a read-only
   helper that opens the best and says how many it judged by title.
5. **Rules on trial.** Count refusals and forced extra turns per rule. Loosen what fires most and finds least; never a
   rule that guards secrets, history or money.
6. **Ideas, each attacked.** Keep those that run as code at a moment and cost nothing at the start.
7. **Build the draft** in `loadout/presets/experiments/`. Apply it to a throwaway repo with `--local`, fire its start
   hooks, and read what a session would be told. This found that keel's steps never reached a later session.
8. **Independent review**, then fix, then the quick selftests of what was touched.
9. **Prove it on GitHub, not on a small PC.** Push a draft PR and let its checks run the full selftests. On a 4 GB PC
   one heavy job at a time; `GHM_SELFTEST_JOBS=3`.
10. **Roll out.** Change `DEFAULT` and `REPLACES` in `everywhereGHM.py`; merge; update each PC's copy (`ghm update`);
    cloud environments whose setup runs `loadout/cloudGHM.py` follow master. Undo: set `DEFAULT` back.
11. **Measure after.** Paired rounds against the old default, priced for the owner first. A loser is undone.

Traps: the commit email (this repo is public: use the no-reply one before the first commit); autosaves can commit what a
running commit is still checking; renames under `loadout/` need the owner's yes; fetch master before any long merge.
