# Recipe: a handoff note kept as a record

**Use it:** only when Max asks for a note to keep. To pass work to the next session, use `/handoff`: it prints one
block to paste, with no file and no commit.
**Why:** a cloud container is deleted; Windows Temp is cleaned. The `perm handoffs` vault is the one handoff folder.
A handoff carries what a session knew, not its settings: settings live in the preset (first-whole-preset/REPEAT.md).

## Steps

0. Let code start it (right name, the sections, and a `## By code` block of what Max typed, commits and files):
   `python -S -B .claude/hooks/idle_handoff.py start <transcript.jsonl> .`
   Your transcript is the newest file in `~/.claude/projects/<this folder, slashes as dashes>/`; on Linux:
   `ls -t ~/.claude/projects/*/*.jsonl | head -1`. Then fill each section it made. Steps 1-2 say what it holds.
1. Name: `workshop/vaults/perm handoffs/YYYY-MM-DD_HHMM_<session>_<slug>.md`; working files, if any, in a folder of
   the same name beside it. Add a row to that vault's `VAULT.md`.
2. Sections (the ones `cache.handoff` writes, from `.claude/hooks/idle_handoff.py` SECTIONS): Goal in Max's words;
   Read first (three at most); Where the work stands (each line marked seen live / measured / simulated / read /
   not checked); What landed and how each was proven; What was wrong and how it was caught; Forks; Closed: do not
   reopen unless; Open gates; Rent; Honest ledger; First commands; Deliberately not done; Only Max can do; Traps.
3. Commit and push it, since it is a record. The next session never depends on it.

## Real example

`workshop/vaults/perm handoffs/2026-11-25_0453_012R3CnbQ_rescue-of-the-lost-branches.md`.
