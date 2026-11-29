---
description: Check whether this workspace's GithubMaster pieces are present, current and running
argument-hint: [folder]
allowed-tools: Bash(ghm:*)
---
Run `ghm doctor $ARGUMENTS` (no argument: the current folder). Then tell the user, in plain words:
- "alive" means every piece works;
- each fault, one line each, with what it stops and the fix (`ghm apply <folder>` brings a workspace up to date;
  `ghm ready <folder> --install-tools` installs missing programs).
Ask before running any fix.
