---
name: refusal-digest-recent
description: Lists recent guard refusals grouped so patterns show. Use when a guard keeps refusing, to find what keeps tripping it, or when the owner asks for "the refusal history". Read only.
---

# Refusal digest (recent)

The guards write each refusal to a ledger in the repo's git folder. This version reads the last N lines,
whether the owner has seen them or not, to show a pattern across a session or a week of work. It is for
finding what keeps getting refused, not for telling the owner what is new (use `refusal-digest-unseen` for that).

## Steps

1. Run it, with N the number of refusals to show (10 if the owner gives none):
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/refusal-digest/refusal_digest.py <repo> --last <N>
   ```
2. Read the grouped lines. A line with a high count is the pattern to explain.
3. For the top pattern, read the guard that wrote it (its name is in the `by:` field) and say what would make
   the session stop hitting it: a different file layout, an existing module to extend, or a line the owner adds.
4. Report in this shape:
   ```
   REFUSAL HISTORY (last <N> of <total>): <count> refused
   most often: <by>: <what> (x<times>)
   the pattern: <one line>
   suggest:     <a change the owner can make, or "none: the guards did their job">
   ```

## Rules

- This only reads the ledger. It never clears it or the shown mark.
- A guard that refuses often can be right. Say whether the refusals look like real problems or false alarms;
  do not argue for removing a guard.
- Changes to a guard, a settings file or a deny rule are the owner's decision. Ask first.

## When

List the last refusals the guards made in the repo, seen or not, grouped by guard and message, so a pattern shows (the same copy refused again and again, one check failing every turn). Use when a guard keeps refusing, to find what keeps tripping a guard, or when the owner asks for the refusal history. Reads only.
