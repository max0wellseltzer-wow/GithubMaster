---
name: ship-of-theseus
description: Code survival analysis for one file - walk its git history (with --follow across renames), carry every line's origin through each version, and report the survival curve of the ORIGINAL lines, the code half-life (versions and days until 50 percent replaced) and the first version where under X percent of the original remains ("it stopped being the original ship"); also hosts the shared git plumbing (git(), log parser, test-repo builder) the other lineage skills import. Use this whenever Max asks how much of a file is still original, how fast code gets rewritten, whether CLAUDE.md or a module is "the same file" it started as, or wants a half-life for code. Pairs with juvenile-form, linkage-map, atavism-check, speciation, half-life, lindy and tree-status.
---

# ship-of-theseus

Seed: Max, 10-13, *"Model these skills from both the flora and the fauna and all the kingdoms besides and inbetween … stretch the definitions of reproduce …"*, swept by kingdom-sweep into a wave that reads git history the way biology reads lineages. The real concept is the Ship of Theseus (Plutarch, *Life of Theseus* 23): if every plank is replaced, is it still the same ship? In software it becomes code survival analysis, as in Erik Bernhardsson's *The half-life of code* (git-of-theseus, 2016). Each line of the first non-empty version is tagged "original". Every later version is line-diffed against the one before it (difflib, no autojunk). Matched lines keep their tags and new lines are tagged new, so pure insertions never count as replacement.

## The tool (ships with this skill)

`theseus.py` - pure stdlib, selftest 11/11 on a temporary repo built in one `git fast-import`:

```
python theseus.py REPO PATH [--threshold 10] [--max-versions N]
python theseus.py --selftest
from theseus import survival, report
res = survival(repo, "CLAUDE.md", threshold=10)   # rows: sha, time, path, lines, orig, pct; half_life_*; stopped_*
```

Shared plumbing (the other four lineage skills import it with `sys.path.insert(0, SK / "ship-of-theseus")`, so there are no copies): `git(repo, *args)`, `git_rc`, `require_repo`, `rel_in_repo`, `verify_rev`, `log_commits(repo, *log_args)` (a `--numstat` parser that handles rename forms), `show(repo, rev, path)`, plus the selftest helpers `make_repo`, `build(repo, commits)` and `rmtree` (which chmods read-only `.git` objects on Windows).

## Uses and limits

- Use it to ask whether a file is still the thing it was named for, to compare churn across files (run it on each), and to back up a "rewrite it" or "it's stable" claim with numbers.
- Survival is measured by line identity. A line that is only re-indented or reworded counts as replaced. A block that is moved counts as deleted and inserted, because difflib keeps only one ordering.
- `--follow` tracks a single file through renames. It does not follow content that moves between files, so a split-out module reads as mass replacement.
- Merge commits are walked in `git log` order, and on a busy branchy file the "previous version" is only the previous one in the log. Read the curve as approximate there.
- Every git spawn costs about 0.35 s on this machine, and each version needs one `git show`, so use `--max-versions` on files with a long history.
