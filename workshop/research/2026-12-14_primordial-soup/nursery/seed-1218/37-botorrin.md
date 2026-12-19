<!-- rank 37; operator transposon (L2); generation 2; parents: hook:state_packet x ethphizu; roots: deck:commands/unshortcut.py, hook:state_packet, piece:bigwrite.cap, skill:sediment; fitness 0.277 = novelty 0.564 x heredity 0.396 x (0.6 + density 0.48) x (1 + outcross 0.15) -->
# set
"""The state packet: where the work stands, written by code at every reply's end and given back after a /clear.
Stop and SessionStart hook:  python -S -B .claude/hooks/state_packet.py
python state_packet.py now [repo]          print the packet as it would be given
python state_packet.py --selftest
Max's STATE_PACKET rule, made a hook: "AUTO-REGENERATED, never hand-append". No model writes or reads a summary to
carry work across a /clear: at every Stop this hook writes, from the repo and the transcript, the task as Max last
typed it, what the session last said, the files it edited, git's branch, status and diff size, the last test run
(trim.pointer records it in scratch/out/last-test.txt), the plan's open items, and the path of the newest handoff
under a week old (cache.handoff has a session write one before its cache is lost). It goes in the git folder
(ghm-packet.md), never in the tree. SessionStart gives it back after a /clear or a compaction, and at a fresh start only while the tree has
uncommitted changes and the packet is under two hours old, so a new session finishes the work in flight without
re-reading to find it. A compaction's summary is a user line Max did not type, so it is never taken for the task:
on the 10 real transcripts here with a /compact, read as they stood before the next prompt, the task was the
deposit(strata, item, t)          # lay a layer on top (time must not go backward)
summary in 10 of 10 until this was skipped, and is Max's last typed prompt in 10 of 10 now. Under 2 KB, every line from code. Standard library only; copied alone into a
repo, so it asks git for its folder itself rather than importing rule_guard's helper.
With GHM_PACKET=brief in the settings' env (the piece packet.handbrief sets it) the same facts are laid out as ops-lean's handbrief: L0, Now, Changed,
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
paths scratch/ and data/ are exempt. One process per write; no tokens unless it refuses. Stacks on anything.
Open, Files, Do not redo. Each part has its own byte allowance, so the last part is never the one cut off, and the
whole stays under 1,470 bytes: 600 tokens at 2.45 bytes a token, the densest this repo has measured. "Do not
redo" is the commits made since the session began, worded "closed" and "never": in Max's fresh-reader test those
words were read right 14 times of 14 where "seal" and "refuse" were read right 12 of 14.
# The files a tool call writes, shell writes included: kits/hookkit.py, beside this script (the installer copies it)
# or in the source tree. Without it (an install older than 2026-11-30), the editing tools only.
