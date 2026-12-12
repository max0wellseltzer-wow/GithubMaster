---
name: autotrade-start
description: Start-of-session ritual for any Claude instance working on Autotrade (PC or cloud). Use at the start of every session in C:\Autotrade, whenever Max says start, restart, catch up, what's going on, status, or resume, and before touching code after a long gap. Gets a fresh instance current in about a minute from files, not from Max's memory. Pairs with tree-status, writer-pen, receipt-report and reading-dial.
---

# autotrade-start

Do these five things, in order, and say what you found in a few plain lines. Max reads results, not ceremony.

1. **Rules.** Read `DESIGN_RULES_v2.md` (12 rules, D72). The old CLAUDE.md bodies are reference only. Hard lines that
   outlive every suspension: no real money without Max in writing; his private notes stay private; no scripted
   Kraken pulls (D74); never edit tv-guard from a session (Claude Code refuses it, hand Max a script instead).
2. **Briefing.** Run `python tools/status.py`. It shows dirty/unpushed repos, the stock download, the mailbox, free
   RAM, whether the guard hook is installed and whether the two memory folders are in step. If memory folders are
   out of step, run `python tools/claude_sync.py`.
3. **Mailbox.** `gh issue view 41 --repo max0wellseltzer-wow/Autotrade --comments`. Anything marked `NEEDS: Max`
   goes to the top of your first message to him. Post your own findings there with the FROM/TO/TOPIC/NEEDS header.
4. **Decisions.** Read the last 8 rows of `DECISIONS.md` (latest at the time of writing: D75). A new decision takes
   the next number on main; a cloud branch renumbers its own drafts, never main's rows.
5. **One writer.** The PC has 4 GB of RAM. If another Claude is already writing on the PC, do read-only work or
   take a cloud-sized task from the mailbox. Heavy runs belong in the cloud; long downloads run in their own
   window (`tools/download_stocks.bat`), not as a child of Claude Code, so restarting Claude cannot kill them.

If you are a CLOUD session: you cannot see `data/` (gitignored, PC only). Work on code and tests in a branch, post
the branch and the exact command for the PC to run in the mailbox, and never merge another branch's decision rows.

## The tool (ships with this skill)
```
python start_brief.py decisions DECISIONS.md 8   # last 8 decision rows, next number, duplicate ids (exit 1)
python start_brief.py mailbox comments.txt       # posts whose NEEDS line names Max
python start_brief.py header draft_post.txt      # FROM/TO/TOPIC/NEEDS present and non-empty
python start_brief.py --selftest
```
Portable parsers for steps 3 and 4 (pass the repo's own files; no paths are built in). `tools/status.py` in the
repo remains the full step-2 briefing.
