---
name: handoff
description: Turns this conversation into one handoff block to copy and paste into a new session. Use when asked for a 'handoff', to 'continue in a new session', or 'wrap this up for the next one'.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
allowed-tools: Bash(git status:*), Bash(git log:*), Bash(rtk git status:*), Bash(rtk git log:*)
---

Reply with the handoff itself: one fenced block the user copies and pastes into a new session. Write no file, commit nothing for it, push nothing for it, and do not start or propose a session.

The block must work alone. The next session may run on another machine and see only the paste, so never point at a temporary file, this conversation, or a note.

Open and close the block with four backticks, so code fences inside it survive. Inside, in this order, each part short and left out when empty:
1. `Next: <the exact first command or action>`.
2. The goal, in the user's own words.
3. Where the work is: repo, branch, pull request, and the command that fetches the branch.
4. What is done, each with the command that proves it.
5. What is left, with the first step of each.
6. Decisions and standing rules from the user that still bind, and dead ends not to try again.
7. Traps, and what only the user can do.
8. Skills the next session should use.

Point at committed work by path, commit or URL instead of pasting it. Before writing, run `git status --short` and `git log --branches --not --remotes --oneline`, each as its own call: work that is not pushed is named in the block as missing from the remote, and the user is told in one line above the block. That is about the work, never about the handoff.

Leave out API keys, passwords and personal information.

If the user passed arguments, they say what the next session is for: fit the block to that.

Nothing after the block.
