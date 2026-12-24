---
tags: [guards]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

edit_counter.py is a hook we install into repos as .claude/hooks/edit_counter.py. Next week it ships inside a Claude Code plugin instead, so no installer runs and the script sits in the plugin's own folder. Fix where it keeps its state so it works from the plugin and never shows up in anyone's git status, and show me it works.

Input files: edit_counter.py
