---
name: first-bad-commit
description: Finds the commit that broke a command in about 15 runs, in throwaway worktrees. Use when a test passed before and fails now, asked 'which commit broke it', or before a manual git bisect.
---

# First bad commit

Finds the first commit where a command fails. It gallops back to a good commit, then halves the gap. It never
checks out or resets the folder you work in. No model is used: it costs only the time of the command's runs.

## Steps

1. Write the command exactly as it runs in the repo, e.g. `python -m pytest -q tests/<test_file>.py`.
   It must exit 0 when good and non-zero when broken.
2. Check it is stable: run it twice at HEAD. If the result flips, stop: a flaky command gives a wrong commit.
   Fix the flakiness first.
3. Check it needs no ignored files (a virtual environment, `.env`, built output). A worktree holds only what
   git tracks. If it needs one, the tool reports "fails in every commit"; say that is why.
4. Run the finder from the repo:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/bisect/bisect.gallop/first_bad.py "<command>" --repo <repo> --timeout 600
   ```
   `--timeout` is the seconds one run may take (default 600).
5. Read the first line of the output:
   - `FIRST BAD ...`: the commit, the last good one, the files it changed, and the failure's last lines.
   - `passes at HEAD`: the break is in uncommitted work. Not a bisect problem.
   - `fails in every commit`: the command needs something git does not track, or it never passed.
6. Show the user the commit's changed files and the failure lines. Do not revert anything.
7. To check the finder itself first: `python3 -B {{GHM}}/loadout/kits/test/bisect/bisect.gallop/first_bad.py --selftest`.

## Report

```
COMMAND:  <command>
RESULT:   FIRST BAD <sha> | passes at HEAD | fails in every commit | could not run (<why>)
GOOD:     <last good sha>
FILES:    <files the bad commit changed>
FAILURE:  <last lines>
NEXT:     <revert | fix the flaky test | commit the work first>
```

## Rules

- Never run `git bisect` in the working folder; this tool exists so you do not have to.
- Never revert the bad commit yourself. Name it; the user decides.

## When

Find the commit that broke a command in about fifteen runs for a break a hundred commits back, without touching the working folder. Use when a test or command passed before and fails now, when someone asks which commit broke it, or before a manual git bisect. Uses throwaway worktrees.
