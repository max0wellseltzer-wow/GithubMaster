---
name: Plain How To Answers
purpose: max-rules
when: For simple \how do I\ questions (copy/paste, basic PC tasks), give numbered click-by-click beginner steps first, no…
source: C:/Autotrade/claude_components/memory/plain-how-to-answers.md
---
---
name: plain-how-to-answers
description: "For simple \"how do I\" questions (copy/paste, basic PC tasks), give numbered click-by-click beginner steps first, no jargon or diagnostics"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8d9e746c-4cdd-4dba-9da0-7966ee8e63d5
  modified: 2026-10-19T22:37:49.353Z
---

When Max asks a simple how-to (e.g. "its a command prompt how do I copy and paste", 2026-10-19), answer with numbered, click-by-click steps written for someone who has never done it, and do it in the first reply. Don't give a terse list of shortcuts, registry values or console-mode probes.

**Why:** Max asked the same copy/paste question across four turns. Shortcut lists and registry and console-mode dumps frustrated him ("explain how to copy like I don't already know how to do it"). He was satisfied only when he got plain numbered steps (title bar → Edit → Mark → drag → Enter).

**How to apply:** Check facts quietly if needed, but the reply itself is plain steps plus one fallback. Now a skill: **beginner-steps** (with a lint), and **terminal-copy-paste** for the terminal case. Related: [[take-max-literally]], [[stop-wasting-tokens]].
