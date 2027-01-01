---
name: already-done
description: "Before fixing a bug or file someone else may also be on: already.py lists base-branch commits and open PRs that touch the same files, so the fix is not made twice."
---

Run it before the first edit of a fix, and again before pushing if the work took long. It costs one `git fetch`
and a few `gh api` reads. Finding the same fix after the gate, the proof and the push costs about ten minutes and a
merge conflict.

```
python .claude/skills/already-done/already.py FILE... [--base master] [--prs 30]
```

- **BASE** lines: the base branch already changed these files since your branch left it. Read those commits first.
  If one is your fix, drop yours and take theirs.
- **PR** lines: another open PR touches the same files. Read its diff. If it is the same fix, do not make a second
  one; say so to the owner, or build on its branch only if they ask.
- **CLEAR**: nobody else is on these files now. Go ahead.
- **UNSURE**: nothing was found, but the fetch failed or the open PRs were not read. It names which. Not an
  all-clear: mend what it names and run it again.

Origin: on 2026-12-04 two sessions fixed guide.learn's `install.py --help` in parallel (GithubMaster #226 and the
session behind `38a71b5c`). Run from #226's starting point, this tool names `38a71b5c`. For the wider question
("did a sibling session build this idea already?", by words, not files), brain's `kin.py ask WORDS` reads every live
claude/* branch.
