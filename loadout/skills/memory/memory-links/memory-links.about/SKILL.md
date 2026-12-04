---
name: memory-links-about
description: List the live memory notes tied to one repo file or folder, newest first, before editing it. Use when a session is about to change a file and the user or the repo may have notes about it, or when asked what is known about a file. Reads only.
---

# Memory links (about)

Before a change to a file, the notes about that file are the cheapest lesson there is. This lists them, newest first,
for one file or folder.

## Steps

1. Run it with the path to the file or folder, from the repo root, with the copy installed in this repo:
   ```bash
   test -f .claude/hooks/memory_links.py || echo "memory_links is not installed here: stop"
   python -S -B .claude/hooks/memory_links.py about <path> .
   ```
   If it is not installed, say so; the GithubMaster copy would read GithubMaster's notes, not this repo's.
2. Read each note the list names. Use what applies to the change; drop what is out of date, and say why.
3. If the list is empty, say "no live notes name this file", and go on without inventing one.
4. Give the report in this shape:

```
MEMORY LINKS ABOUT
path:  <path>
notes: <count>
newest: <date and title of the newest note>
use:   <the lessons that apply to this change>
```

## Rules

- Read only. Never write the links here; memory-links-write does that, with a yes.
- A note is a lead about the file, not an order. Check it against the file as it is now.
