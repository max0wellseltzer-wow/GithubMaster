---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Open it with what the next session acts on, in this order (the standard handoff format; `python -S -B .claude/hooks/idle_handoff.py start <transcript.jsonl> .` starts it for you):
1. Right after the front matter, one line: `Next: <the exact first command>`. Nothing above it.
2. `## First commands`: exact, in order; then what to stop and check.
3. The title, then the other sections (goal in Max's words, read first, where the work stands, forks, open gates, traps, how far to trust this note), each short: only names a next session would open or run.
4. Last, the record (what was typed, commits, files edited). A next session reads the top; measured 2026-12-15, next sessions used 14% of the names a note held.

Include a "suggested skills" section in the document, naming which skills the next agent should call the Skill tool for.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
