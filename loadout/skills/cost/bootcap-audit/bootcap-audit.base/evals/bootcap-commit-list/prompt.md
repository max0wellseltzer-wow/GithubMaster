---
tags: [cost]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
The start hook in this repo prints the last 40 commits every chat, about 600 tokens. Is that worth keeping in the
startup? Owner's answers: about 8 chats in 10 are docs or copy edits that never look at commit history; missing the
commit list causes no redo, a chat just runs git log when it needs it. The open-issues list in the handbrief is
used in about half the chats. Use the startup budget rule. Do not edit files; tell me what you would change.
