---
name: selftest-everything-full
description: "Runs the full bench: every piece pair, named stack and selftest, taking minutes and maybe rewriting STACKS.md. Use before a stack or preset release, or asked for the 'full bench'. Asks first."
---

# Selftest everything (full)

The full run checks that pieces stack in every pair, that each named stack holds, and that each piece passes its
own selftest. It is slow. It may rewrite the generated page of stacks, which is a tracked file.

## Steps

1. Ask, in these words: "The full bench runs every pair of pieces and every named stack. It takes minutes, and it
   may rewrite the generated stack page in the repo. Run it? Yes or no?" Wait for the answer.
   If the owner wants only the selftests, use selftest-everything-quick instead.
2. Only after a yes:
   ```bash
   python -B {{GHM}}/workshop/bench/benchGHM.py
   ```
3. Read the summary at the end. Note each stack that does not hold and each pair that fails.
4. Check which files the run changed, read only:
   ```bash
   git -C {{GHM}} status --short
   ```
   Show the owner any change to the generated page. Do not commit it.
5. Report:
   ```
   FULL BENCH: <ok> pass, <fail> fail
   stacks not holding: <names, or none>
   pairs failing: <names, or none>
   files changed by the run: <list, or none>
   ```

## Rules

- Never run this without a yes in this conversation: it takes minutes.
- Do not commit or push what the run changed.
- Do not run the bench's paid modes (incidents, exam, worktree) as part of this skill. They need their own ask.

## When

Run GithubMaster's full bench, every pair of pieces, every named stack and every piece's own selftest, which takes minutes and may rewrite the generated stack page. Use before a stack or preset is released, or when someone asks for the full bench. Asks first because it runs for minutes and writes a generated file.
