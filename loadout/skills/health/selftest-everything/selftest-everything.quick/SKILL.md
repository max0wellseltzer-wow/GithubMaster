---
name: selftest-everything-quick
description: Runs every piece's selftest in seconds and reports passes. Use after editing a piece, before a commit, or asked 'do all the tools still pass their tests'. Reads only; selftest-everything-full does pairs and stacks.
---

# Selftest everything (quick)

Each piece carries its own `--selftest`. This runs all of them in one command and names the ones that fail.
It takes seconds and changes nothing.

## Steps

1. Run the selftests:
   ```bash
   python -B {{GHM}}/workshop/bench/benchGHM.py --selftests
   ```
2. Read each line. An `ok` line passes. Any other line is a failure, and names the piece.
3. For each failing piece, run its own selftest by itself to see the error. Show the first error line only.
   Example: `python -B <path to the piece>.py --selftest`.
4. Report in this shape:
   ```
   SELFTESTS: <ok> pass, <fail> fail
   failing: <piece name, the first error line>, or none
   ```

## Rules

- Read only. Do not fix a failing selftest in this skill. Report it.
- A selftest may write to a temporary folder, not to the repo. If one writes to the repo, say so.

## When

Run every GithubMaster piece's own --selftest and report which pass, in seconds. Use after editing any piece, before a commit, or when someone asks "do all the tools still pass their own tests". Runs only the selftests and reads only; for the slow run of every pair and stack, use selftest-everything-full.
