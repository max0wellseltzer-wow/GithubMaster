---
name: compaction-survival-kit
description: Recovers the owner's last messages word for word and uncommitted files after a compaction. Use right after a compaction or summary, when rulings may have been paraphrased, or on "what was left unsaved". Read only.
---

# Compaction survival kit

A summary turns the owner's words into "the user gave feedback", and forgets files left uncommitted. This gets back
the owner's own last messages, exactly, and the uncommitted files, so the session can check the summary against them.

## Steps

1. Find this session's id, and check that the owner's copy was saved at the last compaction. The copy lives in the
   repo's `scratch/compact/` folder, named by the session id:
   ```bash
   ls scratch/compact/ 2>/dev/null
   ```
   If there is no copy, say "no saved owner words for this session" and go to step 3.
2. Print the owner's words after the compaction. Use the copy installed in this repo, which knows this repo's folders. Pass the same session id:
   ```bash
   test -f .claude/hooks/compact_keep.py || echo "compact_keep is not installed here"
   echo '{"source": "compact", "session_id": "<session id>"}' | python -S -B .claude/hooks/compact_keep.py --after
   ```
   If the hook is not installed, say so and stop at step 3. Do not run the GithubMaster copy: it reads GithubMaster's folders.
   The printout gives the owner's last messages, oldest first, copied word for word. Where the summary differs, they win.
3. List the uncommitted files, which a summary may have forgotten:
   ```bash
   git status --short
   ```
4. Give the report in this shape:

```
SURVIVAL KIT
owner words: <count of messages recovered, or none saved>
summary:     <each place it differs from the owner's words>
uncommitted: <count, and the files>
next:        <the first thing to re-check>
```

## Rules

- Read only. The owner's words are never reworded in the report: quote them.
- Where the summary and the owner's words differ, the owner's words win. Say so.
- The copy is read from scratch, never from the transcript by hand.
- Run from the repo root, so the installed hook finds this repo.
- Run from the repo root, so the installed hook finds this repo.

## When

Recover what a session must not lose after a compaction - the owner's last messages word for word, and the files left uncommitted. Use right after a compaction or a summary, when the owner's rulings may have been paraphrased, or when asked what was left unsaved. Reads only.
