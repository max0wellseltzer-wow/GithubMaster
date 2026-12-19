---
name: compact-brief-keep
description: Print what a compaction summary of a long session must keep word for word, and what it may drop, plus the facts read off the workspace. Use before a session is compacted, or when the summary is to be checked against what must survive. Reads only.
---

# Compact brief (keep)

When a session's context fills, the summary replaces the conversation. What the summary drops is gone. This prints
the rule the summary must follow: the owner's own words, open questions, and uncommitted files, verbatim.

## Steps

1. Print the keep rule and the facts this repo can state exactly. Use the copy installed in this repo, which reads this repo's files:
   ```bash
   test -f .claude/hooks/compact_keep.py || echo "compact_keep is not installed here"
   echo '{}' | python -S -B .claude/hooks/compact_keep.py
   ```
   If it is not installed, say so. The GithubMaster copy at `{{GHM}}/loadout/kits/remember/compact/compact.base/compact_keep.py` prints the same keep rule, but its facts lines describe GithubMaster, not this repo: mark them so.
2. Read the printed KEEP block. It lists what is carried word for word and what may be dropped.
3. If a summary already exists, check it against the KEEP block: each owner word, open question and uncommitted file
   must appear in it as written. List each one that does not.
4. Give the report in this shape:

```
COMPACT BRIEF (keep)
must keep:  <count of items in KEEP>
facts:      <the workspace facts the printout gave>
summary:    not checked | <count missing>, list of missing items
```

## Rules

- Read only. The printout is advice to the summary writer, not an edit to the session.
- Owner words are copied exactly, with their typos. Never reword a ruling.
- Pair this with compact-brief-indra when the summary's form also matters.
