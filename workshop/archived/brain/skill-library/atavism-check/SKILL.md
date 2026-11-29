---
name: atavism-check
description: Find code that was deliberately deleted in git history and later came back - replay first-parent history as patches, track a whole-tree count per whitespace-normalised line, and report every line whose count fell to zero (a death, not a move) then rose again and still exists at REV, with the deleting commit, its full message (why it was removed) and the reintroducing commit; optional regex mode via git log -G. Use this whenever Max asks whether a removed workaround, retry, flag or hack has crept back, why something was deleted before, whether a fix got undone, or before re-adding code he remembers removing. Pairs with scar-to-rule, immune-memory, ship-of-theseus, juvenile-form, diff-patch and land-a-change.
---

# atavism-check

Seed: Max, 10-13, *"Model these skills from both the flora and the fauna and all the kingdoms besides and inbetween …"* (the kingdom-sweep lineage wave). The real concept is the atavism, an ancestral trait that reappears after generations of absence, like hind-limb bones in whales or a tail in humans. Darwin wrote about it as "reversion", and Hall (1984, *Biological Reviews*) explained it as a developmental program that is silenced but not lost. In code it is the silent retry, the workaround or the feature flag someone removed on purpose, with a reason in the commit message, that is back now, usually without anyone rereading that reason.

## The tool (ships with this skill)

`atavism.py` - pure stdlib, imports the git plumbing from `ship-of-theseus/theseus.py`, selftest 13/13:

```
python atavism.py REPO [--rev HEAD] [--pattern REGEX] [--min-len 12] [--path P ...] [--top 20]
python atavism.py --selftest
from atavism import find_atavisms
for a in find_atavisms(repo, pattern="retry"):
    a["line"], a["deleted"]["sha"], a["deleted"]["msg"], a["reborn"]["sha"]
```

How it works: `git log --reverse --first-parent -p -U0` is replayed, and a count is kept per normalised line across the whole tree. A move inside one commit nets to zero, so it is not a death. A line that dies, is reborn and dies again is not reported. Presence at REV is confirmed with `git grep` on that tree.

## Uses and limits

- Use it after a merge wave or a long multi-session stretch to catch fixes that were quietly undone. Feed each atavism's deletion reason to scar-to-rule, or turn it into a guard. Before re-adding remembered code, run it with `--pattern` to read why the code was dropped.
- The unit is a line. A rewritten block that comes back reworded is invisible, and generic lines (`return None`, imports) can show up as false atavisms. Raise `--min-len` or use `--pattern` to cut that noise.
- It follows first-parent history only. Work that came in through side branches counts at the merge commit.
- `--pattern` is passed to both `git log -G` (POSIX extended regex) and Python `re`, so keep it to plain alternations and literals.
- The whole patch history is read into memory, so on a large repo narrow it with `--path`.
