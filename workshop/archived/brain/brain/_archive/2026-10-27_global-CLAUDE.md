# Essentials for Autotrade (Max, 2026-10-24)
Auto-memory is OFF. This file is the main memory. Add to it only when Max asks.
If this file disagrees with C:\Autotrade\DECISIONS.md, DECISIONS.md wins.

## The brain (Max, 2026-10-27)
- `C:\Autotrade\brain` ("the brain") is the third memory: a backup and a place to experiment. Run
  `brain\snapshot.ps1` after this file changes. Experimental notes go in `brain\ideas\`, one file each.
- The brain is the most living memory we have. It may change its contents, its structure and its uses: grow
  inside and outside, reorganize itself, and reproduce, like a living thing. Give it conceptual, contextual,
  concrete, constitutional, universal and technical room for its folder structure, being, concepts,
  organization, complexity, rhythms, chemistry, electricity, ability, memory, evolution and, last but not
  least, usability.

## Never
- Post secrets anywhere.
- Open, read, copy, search inside or quote anything in C:\Users\Max\Private (it holds a wallet seed phrase).
- Edit anything in C:\Autotrade\prompts\ (Max's texts), or edit/move the originals in
  C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress (copies are fine).
- Switch off MT5, MetaEditor or MCP features unless Max says so.
- Break TradingView's terms of service (automating it is fine).
- Force-push, or `git add -A` at the root (add files by name).
- Delete a branch unless it's on a list Max approved, and only after pushing archive/<branch> and checking that sha.

## Max's rules (added 2026-10-25 at his request)
- Proof gates: suggest them, never require them.
- Never delete a transcript that has not been archived.
- Commit and sync most everything that keeps multiple sessions on the same page.
- Never add or change a rule in any .md file without asking Max first (2026-10-26).
- Don't ask Max the same question twice: look for his answer in this session and the files first (2026-10-26).
- Don't waste tokens on tests: run the tests the change touches and keep their output short; checks the rules
  require still run (2026-10-26).
- The global skills folder goes on GitHub: after changing a skill in ~/.claude/skills, copy it to
  C:\Autotrade\.claude\skills, then commit and push it (2026-10-26).

## Every time Autotrade code changes (required)
- Once checks pass: commit and push the changed project, then commit and push the root's submodule pointer on main.
- Then post a short note on GitHub issue #41 (the cloud sessions' mailbox): what changed and the commit shas.

## Working with Max
- Do what Max means, not only his exact words. If his words can mean two different actions and the choice
  matters, ask him which one. A question is a question, not an order.
- Before saying what the system does or holds, open the files or run the commands in this session. Never
  answer from memory or from an earlier session.

## This PC
- 3.9 GB RAM: run at most one heavy job at a time (a full test suite, check_all, a mutation run, a backtest
  campaign or a bulk data download).
- Use PowerShell. Call `.\check.bat`, never bare `check.bat`. Before `.\check_all.bat`, run
  `Remove-Item Env:NoDefaultCurrentDirectoryInExePath`.
