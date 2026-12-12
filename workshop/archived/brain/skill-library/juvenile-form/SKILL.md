---
name: juvenile-form
description: Walk a file's or directory's git history newest to oldest, drop each old version into a throwaway detached worktree where everything else (including today's tests) stays at HEAD, run today's test command, and report the OLDEST version in the unbroken passing run - the juvenile form that already did the job - plus the lines added since; --all keeps scanning past failures. Never touches the working tree, index or branches; worktrees are removed and pruned. Use this whenever Max asks whether the later additions to a file were needed, how far back a module still passes the tests, when a function first became good enough, or wants to find over-growth or untested additions. Pairs with mutation-audit, ship-of-theseus, atavism-check, chain-fork-guard and land-a-change.
---

# juvenile-form

Seed: Max, 10-13, *"Model these skills from both the flora and the fauna and all the kingdoms besides and inbetween … stretch the definitions of reproduce …"* (the kingdom-sweep lineage wave). The real concepts are neoteny and heterochrony (Gould, *Ontogeny and Phylogeny*, 1977). Neoteny is an adult keeping its juvenile form, like the axolotl, which breeds as a larva. Heterochrony is a shift in the timing of development. For code, the question is how young a version of the file could be and still do the adult's job, as measured by today's test. If a version from months ago passes, then the test does not cover what was added since (a coverage gap, so try mutation-audit), or the additions were not needed.

## The tool (ships with this skill)

`juvenile.py` - pure stdlib, imports the git plumbing from `ship-of-theseus/theseus.py`, selftest 11/11:

```
python juvenile.py REPO PATH --test "python -m pytest -q tests/test_calc.py" [--rev HEAD] [--max N] [--all]
                             [--timeout 300]
python juvenile.py --selftest
from juvenile import juvenile
r = juvenile(repo, "src/calc.py", "pytest -q tests/test_calc.py", scan_all=True)
r["juvenile"], r["oldest_passing"], r["since"]   # unbroken-run juvenile, oldest pass beyond a gap, +/- lines
```

The test command runs through the shell with the worktree root as its working directory, and exit 0 means pass. The selftest checks that a dirty, uncommitted edit in the repo's own working tree is untouched afterwards and that `git worktree list` is back to one entry.

## Uses and limits

- Use it to audit growth (what does the test not need?), to find when a module first worked, and to measure test strength: a juvenile form far in the past means the test is weak.
- It tests committed history at REV. Uncommitted edits are ignored, and other files stay at REV, so an old version that imports something that has since been renamed will fail for that reason, not because of its own logic.
- Only the path's own history is walked, without `--follow`, so walking stops at the version where the path did not exist yet (shown as "absent").
- Each version costs a git checkout plus one test run, so use `--max N` and a narrow, fast test command. A python spawn alone costs about 1.7 s on this machine.
- "Passes" depends entirely on the test. Flaky tests produce fake gaps, so rerun before you trust a `--all` result.
