---
name: token-anatomy
description: Shows where a session's context tokens went, piece by piece, and how often each was re-read. Use when a session cost too much and you must choose the cut, or asked 'where did the tokens go'.
---

# Token anatomy

Each piece of context costs its size once for every later request that re-reads it. This skill ranks the pieces
of one or more transcripts by that re-read cost. Numbers are characters divided by 4, so say "about".

## Steps

1. Pick the transcripts: the session files of the repo (not the `subagents/` folder, unless the helpers are the
   point). The folder is `~/.claude/projects/<folder>/`, with the path rule of `session-bill-last`.
2. Run the anatomy on them:
   ```bash
   python3 -B {{GHM}}/workshop/research/2026-11-25_harness-stacking/kit/anat.py <transcript> [<transcript> ...]
   ```
3. Read the first line: how many sessions, the median size of the first request, the median number of requests.
4. Read the table: the piece, the characters per session, and the re-read tokens per session. The largest re-read
   is the cut candidate. Each piece is named by its kind (`hook:`, `result:<tool>`, `call:<tool>`, `prompt`, `say`,
   `think`).
5. For the top piece, say what it is and whether the session needed it on most requests.

## Report

```
SESSIONS: <n>, median first request <tokens> tokens, median requests <n>
top re-reads (about, per session):
  <piece>  <chars> chars  <tokens> re-read tokens
  ...
cut first: <piece>, because <why>
```

## Rules

- The table counts characters, not tokens of the API. Say "about".
- A piece that is big once and never re-read is cheap. Rank by re-reads, not by size.
- The script is a research kit and reads files only. It changes nothing.

## When

Show where a session's context tokens went, piece by piece (hook output, tool results, prompts, the assistant's own text), with each piece's size and how many times it was re-read. Use when a session cost too much and the cut must be chosen, or when asked where the tokens went.
