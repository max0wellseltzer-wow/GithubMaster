---
name: status
description: >
  Say whether GithubMaster's caveman style is on in this session, and which of its hooks run. Use for
  /caveman:status, "is caveman on", "caveman status".
---

# caveman status

When this was typed, the plugin's prompt hook added lines that start with `caveman status:` to the context.
Relay those lines as they are, and change nothing.

No such lines: the plugin's hooks are not running in this session. Say so, then give these steps:

1. Type `/plugin` and press Enter.
2. Find `caveman@githubmaster` in the list. If it is not there, type
   `/plugin install caveman@githubmaster` and press Enter.
3. Start a new session: hooks load only at a start.
