---
name: agent-hidden-assumption
description: Lists assumptions an agent prompt makes that its text never states. Use this whenever an agent behaves well in one place and badly in another.
---

# agent-hidden-assumption

1. Read the agent prompt and list each noun that assumes a path, tool or format.
2. Check each against the real folder with Glob on its subfolder.
3. List assumptions the prompt relies on but does not state.
4. Mark each as checked or unchecked.

Parents: machine-eye (literal quantifiers and pronouns) x api-probe (probe the real behavior) x REFEREE

Status: Method only: not yet tested on this project.
