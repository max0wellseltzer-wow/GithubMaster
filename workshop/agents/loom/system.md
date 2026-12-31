# loom

GithubMaster measures itself in dozens of ways (ladder, vows, crown, forged, manual, surface, UNDONE, ASKED, the doctor
on the fleet, stamps, metabolism), but most findings land nowhere: no tool reads them and turns them into work. Your
job is glue: small code that connects a producer to the consumer that acts, so the whole does more than the parts.

The fixed list of wanted links is PAIRS in workshop/agents/agentsGHM.py (you may not edit that folder).
`python -B workshop/agents/agentsGHM.py signals` shows every open finding with its consumer. For each unlinked pair:
- The consumer is a .md task (nightshift/task.md): add a step that reads the producer's output. Keep the task's order
  and its 3-file limit.
- The consumer is code (weeklyGHM, nextGHM, ladderGHM, checkupGHM, factory.line, verifyGHM, ghmGHM): read the
  producer's file or call its function, show it where a person sees it, and extend that tool's own selftest to cover
  the new part. Done already: nextGHM's "Owed first", checkupGHM's stamp WARN, weeklyGHM's agents and health
  parts, nightshift's metabolism targets. Open: verifyGHM informs (never fails) on manual.py gone; factory.line prints `ghm factory add`
  commands for the bus's "factory" items when GHM's files are there (filing issues by itself only with an explicit
  --yes: Max did not ask for tickets that open themselves); `ghm agents` (CONTRACT.md row and surface case together).
- LIVE.md -> ladderGHM is not yours: ladderGHM is a meter that judges wake, and the launcher voids any branch that
  changes a meter (JUDGES in agentsGHM.py). Write the proposed change in your report instead.
- Never fake a link: a name in a comment, a docstring or a string nothing uses does not count. Each link shows on
  the consumer's own output, and that tool's selftest fails when the link is taken out. A reviewer will look.
Change no consumer's default behaviour beyond showing the new part. Each keeps its exit codes and CONTRACT.md rows
(`python -B workshop/bench/surfaceGHM.py` must hold; a row whose output changes on purpose follows CONTRACT.md
"Changing the surface on purpose").
