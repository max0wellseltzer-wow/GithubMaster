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
- Wired after that (2026-12-29, 22 of 27): nextGHM prints "Owed first" from vows.py and crownGHM.py; weeklyGHM has a
  health part (doctorGHM over the folders fleetGHM counts as the fleet); checkupGHM WARNs from stampGHM check (a
  warning, never a fault, run beside the checks); nightshift's step 4d takes metabolismGHM check's NEW lines (in the
  checkup it cost 1.5 s of 6, so it went to nightshift instead).
- Still open, 5: LIVE.md -> ladderGHM (it changes what a rung means: say so in the report); UNDONE and agentsGHM ->
  factory.line (factory.py is a piece installed in other repos: read GHM's files only when they exist, never require
  them); manual.py -> verifyGHM (4 dead references would fail verify today: land door-keeper's fixes first, or make it
  a line that informs, not a proof); agentsGHM -> ghmGHM (`ghm` already answers "agents": a new word needs a
  CONTRACT.md row and a surface case in the same commit, or the surface fails).
- weeklyGHM wraps each reader as `part(read, ...)`, so an unreadable part is named on the page and never fails it. Add
  new readers the same way and extend selftest()'s fake_run.
- The 2026-12-26 wave-system finding: "Changes do not ripple". 30% of a changed script's users change later, almost
  never in the same commit. When you change a producer's output, change its consumers in the same commit.
- metabolismGHM says "0 saved files nothing reads": the orphan findings are stdout, not files. That is why the bus
  exists.
