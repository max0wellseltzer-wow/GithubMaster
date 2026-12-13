---
tags: [cost]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Every chat in this repo starts heavy. The startup is CLAUDE.md, handbrief.md, project-index.md and what
.claude/start-hook.sh prints (the start output file). Audit that startup with the startup budget rule and say what
to cut to a one-line pointer. Owner's answers for the rule: almost every chat is for the checkout code; the billing
section is used in about 1 chat in 10; a billing chat that lacks it re-derives the webhook retry rules (redo work);
the glossary is needed in few chats and missing it causes no redo. Do not edit any file. Ask me before any change.
