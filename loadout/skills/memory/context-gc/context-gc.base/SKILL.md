---
name: context-gc
description: Names tool outputs nothing refers to any more, so compaction can drop them. Use before compacting a long session, when context is near full, or asked 'what can be dropped'. Reads only.
---

# Context garbage collection

A session's context fills with tool output nobody uses again: a listing glanced at, a file read and never named,
a search whose hits were ignored. A summary written from it carries the dead output along on every later turn.
This names the dead outputs, so they can be dropped before the summary is made.

## Steps

1. Find this session's transcript file: the `.jsonl` file the session writes for itself. If you cannot name it,
   ask the user for its path. Do not guess a path.
2. Run the collector on the transcript. It reads the file and prints the instruction it would give a compaction:
   ```bash
   echo '{"transcript_path": "<path to the transcript .jsonl>"}' | python -S -B {{GHM}}/loadout/kits/remember/compact/compact.drop/compact_drop.py
   ```
3. Read the output. It names each tool output that later turns never referred to. Count them.
4. Keep a dead output out of the summary; keep every output a later turn named. If the output is empty, say so:
   nothing was found dead, or the transcript was unreadable.
5. Give the report in this shape:

```
CONTEXT GC
transcript: <path>
dead:       <count of outputs named dead>
largest:    <the biggest dead output, what it was>
keep:       <the live outputs a summary must keep, or none>
```

## Rules

- Read only. This never deletes the transcript or edits the context.
- A dead output is one nothing referred to; a later question about it would still need it. Say so when it matters.
- If the transcript path is missing, the collector prints nothing. Report that rather than guessing.

## When

Name the tool outputs in a session that nothing refers to any more, so a compaction can drop them. Use before a long session is compacted, when the context is near full, or when the user asks what can be dropped from the context. Reads the transcript only.
