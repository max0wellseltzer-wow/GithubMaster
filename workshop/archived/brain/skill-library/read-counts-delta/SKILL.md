---
name: read-counts-delta
description: Compare note_reads.json between two git commits and report which keys rose, fell or vanished. Use this whenever someone asks what the brain actually read lately.
---

# read-counts-delta

1. Run `git log --format='%h %cs' -- brain/note_reads.json` to list the commits and pick two.
2. Run `git log -p -2 --format='%h %cs' -- brain/note_reads.json | grep -E '^([-+] |[0-9a-f]{7,} )'` to show each commit's changed key lines.
3. Pair the old and new lines per key and print rises, falls and removals with the numeric difference.
4. A fall means the file was rewritten, not unread; say so in the report.

Born from: round-one. Lens: pilot. Parents: note-reads-key-resolver, keys-in-process.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
