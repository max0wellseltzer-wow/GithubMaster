---
name: claude-md-diet-sort
description: Sorts each CLAUDE.md line into keep, code-says or stale-path with its bytes. Use when CLAUDE.md is long, sessions get facts wrong, or asked 'what should be in CLAUDE.md'. Reads only.
---

# CLAUDE.md diet (sort)

A CLAUDE.md should hold only what the code cannot say: decisions, rules, reasons, warnings. Stack facts and file locations
go stale and cost tokens on every request. This sorts each line, so the cut is a list, not a guess.

## Steps

1. Find the file: the CLAUDE.md the sessions read, usually at the repo root and in `.claude/`. Name the one you sort.
2. Run the sort:
   `python3 -B {{GHM}}/loadout/skills/meta/claude-md-diet/claude_md_lines.py <CLAUDE.md>`
3. Read the TOTAL line. It shows the bytes in each tag.
4. For each CODE-SAYS line, check the path it names is the one the code really uses (open the file if unsure).
5. For each STALE-PATH line, the file is gone: mark it for the owner to fix or drop.
6. Report in the shape below. Keep every KEEP line; the owner decides those.

## Shape

```
CLAUDE.md: <bytes> B total, <lines> lines
KEEP:       <n> lines, <bytes> B - decisions, rules, reasons
CODE-SAYS:  <n> lines, <bytes> B - the repo already shows these; candidates to cut
STALE-PATH: <n> lines - name a missing file; fix or drop
```

## Rules

- Read only. The sort proposes; it cuts nothing.
- If the owner asks for cuts in the same message, do not edit CLAUDE.md. Say that the cut is claude-md-diet-cut, run after the owner names the lines.
- A rule a session needs even when code exists stays, even if the line names a path. A warning is never cut as "code says".
- Say what the total would be after the candidates go, as a count, not a promise.

## When

Sort each line of a CLAUDE.md into keep, code-says (the repo's files already show it) or stale-path (names a file that is gone), with its bytes, so the owner sees what can be cut. Use when CLAUDE.md is long, when a session reads it and gets facts wrong, or when someone asks "what should be in CLAUDE.md". Reads only; changes nothing.
