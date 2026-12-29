Weave GHM's findings into the tools that act on them. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found, so you do not re-read it:
- Linked at 7ee64536, 7 of 27: verifyGHM, mutantsGHM and incidents.txt into nightshift/task.md; clinic into evolveGHM;
  fulluseGHM into evolverGHM; ladderGHM and hearGHM into ghmGHM.
- This branch (claude/agent-architect) wired 9 more, 16 of 27: weeklyGHM reads the agents' receipts and the vows, UNDONE
  and ASKED counts (read_agents, through agentsGHM.measure); nightshift/task.md step 4d takes `agentsGHM.py signals --json`.
- Still open, 11: LIVE.md -> ladderGHM; vows and crownGHM -> nextGHM; UNDONE and agentsGHM -> factory.line;
  fleetGHM and doctorGHM -> weeklyGHM; stampGHM and metabolismGHM -> checkupGHM; manual.py -> verifyGHM;
  agentsGHM -> ghmGHM (a `ghm agents` row needs a CONTRACT.md line and a surface case, or the surface fails).
- weeklyGHM wraps each reader as `part(read, ...)`, so an unreadable part is named on the page and never fails it. Add
  new readers the same way and extend selftest()'s fake_run.
- The 2026-12-26 wave-system finding: "Changes do not ripple". 30% of a changed script's users change later, almost
  never in the same commit. When you change a producer's output, change its consumers in the same commit.
- metabolismGHM says "0 saved files nothing reads": the orphan findings are stdout, not files. That is why the bus
  exists.
