---
name: frontmatter-yaml-safety
description: Checks a new skill's description for characters that break the frontmatter. Use this whenever skills are generated in bulk.
---

# frontmatter-yaml-safety

1. Grep the description lines for a colon followed by a space and a space before a hash.
2. Check that the name is kebab-case and the folder matches.
3. Reject names that are reserved device names on Windows.
4. Print the failing lines with file and line number.

Parents: skill-foundry (YAML-safe description gate) x windows-gotchas (hard-won file facts) x VERIFY

Status: Method only: not yet tested on this project.
