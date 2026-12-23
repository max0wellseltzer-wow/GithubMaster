# What this vault is for

This repo is also an Obsidian vault: Max opens it in Obsidian to read, search and steer the work without a chat.

How a session uses it:
- A new note goes in `docs/70-research/ideas/`, started from a template in `docs/00-templates/`.
- Every note starts with a header block (type, date, status), so Obsidian can list and filter it.
- Link notes with relative markdown links, `[text](../folder/note.md)`: links are what Max's graph view shows.
- `.obsidian/` is Obsidian's and Max's. A session does not edit it.

Dashboards in `dash/` (live tables Max reads in Obsidian; a session never edits them):
- `Waiting on Max`: every note with `waiting_on: max`. A question only Max can answer goes there: `python .claude/hooks/memory.py add working "<title>" --ask "<question>"`. They fill in `answer:`; the next session is shown it at start. Until then, do not decide it yourself.
- `Memory`: the memory notes by type, the ones past their `stale_after` date, the ones nobody verified.
- `Recent`: every note changed in the last week.
