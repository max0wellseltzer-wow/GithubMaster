---
name: agent-description-audit
description: Audits the descriptions in .claude/agents for claims their bodies do not support. Use this whenever an agent file is added or edited.
---

# agent-description-audit

1. Read the frontmatter of each file in .claude/agents.
2. Check that the name matches the file name and each listed tool exists.
3. Extract each capability claim in the description and find the body line that backs it.
4. Return unsupported claims as a list with file and line.

Parents: peacock-tail (claims versus code) x skill-health (frontmatter and tool checks) x HONESTY

Status: Method only: not yet tested on this project.
