---
name: memory-as-of-commit
description: Shows what a memory file said at an earlier commit and checks facts name real commits. Use when asked what was true at a commit, a fact looks stale, or before trusting an old one. Reads only.
---

# Memory as of (commit)

A memory file whose facts name the commit they became true at can be read at any past commit. The commit clock
answers "what was true then" from git itself, with no copy kept by hand.

## Steps

1. Check the memory file first. Every fact line must name a real commit:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.clock/memory_clock.py check <memory file>
   ```
   Exit 1 names each fault (a commit that does not exist, an id used twice, a fact with no commit). Report the faults; do not fix them here.
2. Read the file as it stood at a commit (a hex id, never a branch name):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.clock/memory_clock.py asof <memory file> <commit>
   ```
3. Compare the answer with the question. Say which fact changed since that commit, and the commit it changed at.
4. Give the report in this shape:

```
MEMORY AS OF (commit)
file:     <memory file>
commit:   <hex id>
check:    OK | FAULTS <count>
answer:   <the fact or facts as they stood>
changed:  <facts that changed since, with the commit>
```

## Rules

- Read only. Never change the memory file in this skill.
- Use hex commit ids. A branch or tag name is refused by design.
- If the file has no commit ids, the check says so: this version cannot answer. Use memory-as-of-date instead.

## When

Show what a memory file said at an earlier git commit, and check that every fact names a real commit. Use when the user asks what was true at a given commit, when a memory fact looks stale, or before trusting a fact older than the last change. Reads only.
