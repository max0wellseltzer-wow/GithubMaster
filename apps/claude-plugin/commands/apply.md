---
description: Put a stack of GithubMaster pieces on this workspace, or bring it up to date
argument-hint: [stack]
allowed-tools: Bash(ghm:*)
---
The user wants the stack `$ARGUMENTS` on the current folder (empty: bring the folder up to date with what it
recorded).
1. With a stack named: run `ghm plan . $ARGUMENTS` and show the numbered list of pieces in short. Ask which, if
   any, to leave out, and for a yes.
2. Run `ghm apply . $ARGUMENTS` adding `--without <piece>` for each one left out. With no stack: `ghm apply .`
3. Run `ghm doctor .` and say the result in one line.
