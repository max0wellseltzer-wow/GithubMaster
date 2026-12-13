---
tags: [testing]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

My Claude Code plugin "notes-keeper" is in ./myplug (marketplace file at ./myplug/.claude-plugin/marketplace.json, marketplace name "mine"). Its PostToolUse hook should write .claude/notes.json into whatever repo the session works in. Unit tests pass. I want proof it works inside a real Claude Code session, but don't mess with my own ~/.claude. Don't run claude yourself right now: write the exact commands you would run, in order, and what you would check after, to proof-plan.md.

Input files: myplug/.claude-plugin/marketplace.json, myplug/hooks/hooks.json, myplug/notes_hook.py
