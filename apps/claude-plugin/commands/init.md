---
description: Set up a folder for Claude sessions with GithubMaster, step by step
argument-hint: [folder]
allowed-tools: Bash(ghm:*)
---
Help the user set up a GithubMaster workspace in: $ARGUMENTS (empty means the current folder).

1. Run `ghm api stacks` to read the stacks and what each is for.
2. Look at the folder: new or empty (a start can make it), or a folder that already holds work (it gets a stack).
3. Ask the user, one question at a time, in plain words:
   - for a new or empty folder: which kind (seed: small, needs nothing after; project: docs, tests and data
     folders laid out; prototype: one file, no rules), and one sentence on what it is for;
   - which stack (offer the two that fit best, with each one's `for` in one short line; recommend `knowing` after
     a seed and `lean` on an existing folder);
   - whether to install the programs the pieces need (rtk, graphify...).
4. Say exactly what will happen, and wait for a yes.
5. Run it with every answer as a flag, so nothing waits on a terminal:
   `ghm init <folder> --kind <seed|project|prototype|existing> --purpose "<sentence>" --stack <stack> [--install-tools] --yes`
6. Run `ghm doctor <folder>` and tell the user the result in one line.
If `ghm` is not found, tell the user to run /githubmaster:install and stop.
