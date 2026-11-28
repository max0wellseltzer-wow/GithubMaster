# What this vault is for

A small demo vault: open it in Obsidian to see the dashboards draw.

How a session uses it:
- A new note goes in `notes/`, started from a template in `templates/`.
- Every note starts with a header block (type, date, status), so Obsidian can list and filter it.
- Link notes with relative markdown links, `[text](../folder/note.md)`: links are what Max's graph view shows.
- `.obsidian/` is Obsidian's and Max's. A session does not edit it.

- Findings, decisions and preregistrations carry `generated`, `verified`, `sources` and `stale_after`. Leave a field empty rather than guess. Your own report of your work is not a `verified` entry.

Dashboards in `dash/` (live tables Max reads in Obsidian; a session never edits them):
- `Waiting on Max`: every note with `waiting_on: max`. A question only Max can answer goes there: `python .claude/hooks/memory.py add working "<title>" --ask "<question>"`. They fill in `answer:`; the next session is shown it at start. Until then, do not decide it yourself.
- `Memory`: the memory notes by type, the ones past their `stale_after` date, the ones nobody verified.
- `Recent`: every note changed in the last week.
