---
name: submodule-since-last-look
description: Keep the last seen head sha per repo and submodule in a state file and print only the commits that are newer than that across every repo under a root, read-only via git -C log, updating the state only with --mark. Use this whenever Max asks what changed since I last looked, what landed in the submodules, or catch me up on commits. Pairs with tree-status, recent-writes and autotrade-start.
---

# submodule-since-last-look

Mined evidence: hapax-commands counted `git log --oneline` typed by hand 602 times and `git -C` 63 times. Most of those were one question asked again and again across the root and its 9+ submodules: what is new since I last looked? This tool keeps the "last looked" sha so that question gets one answer.

## The tool (ships with this skill)

`since_last_look.py` is pure stdlib and calls the git CLI. Selftest has 8 checks, run on temp repos (about 3 s). They include a planted 2-commit MOVED case, a reset that must show as REWRITTEN, and a planted corrupt state file that is refused.

```
python since_last_look.py ROOT                          # read-only: show what is new, state untouched
python since_last_look.py ROOT --mark                   # same, then remember these heads
python since_last_look.py ROOT --state FILE --depth 3 --first 5 --max 40 --verbose
python since_last_look.py --selftest
```

- **Repos**: ROOT, plus any directory under it (down to `--depth`) that holds a `.git` directory or file. That covers submodules and nested clones.
- **Status per repo**:
  - **NEW**: never seen before. It shows the latest `--first` commits.
  - **MOVED**: it shows `git log <last>..HEAD`.
  - **REWRITTEN**: the stored sha is no longer an ancestor of HEAD (a reset or rebase). It shows the latest commits.
  - **same**: nothing new. This is counted but not printed.
- **Safety**: every git call is read-only and runs with `GIT_OPTIONAL_LOCKS=0`. The state is written only with `--mark`, by atomic replace.
- **State file**: `~/.claude/state/since_last_look.json` by default, or `$SINCE_LAST_LOOK_STATE`. A state file that is not a `{repo: sha}` JSON object is refused and left untouched.

Real run, 2026-10-16, read-only on C:\Autotrade with a scratch state file set to HEAD~3 in every repo, and no `--mark`:
- 12 repos found in 3.4 s.
- tv-blend MOVED 7 new commits (merge parents count) and tv-core MOVED 5. Most of the other repos MOVED 3, each headed by the D161 banner commit.
- quality-kit showed as NEW because it has fewer than 4 commits.

## Uses and limits

- It follows HEAD only, not every branch. Fetch first if you want remote work, because the tool itself never fetches.
- A submodule deeper than `--depth` is missed. Raise `--depth` for deep trees.
- State is keyed by absolute repo path, so a moved clone counts as NEW.
- For a shared machine, use one state file per reader (`--state`) so two sessions do not mark each other's looks.
