---
name: note-rent
description: List brain notes by how often sessions opened them and how large they are, so nobody pays to keep unread notes in the way. Use when choosing what to merge or archive; deletes nothing.
---

# note-rent

`python -I -B scripts/rent.py` prints unread notes, biggest first, from `brain/note_reads.json`. A zero isn't a verdict: new notes and reference notes are expected to score low.

Parents: brain/_sleep's rent idea x token board goal 78

Status: Tool: its selftest passes; its usefulness here is not yet measured.
