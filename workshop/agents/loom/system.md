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
  the new part. For example: ladderGHM counts a LIVE.md FIRED case as evidence (say whether that is a rung note or
  P3, and why); nextGHM marks sheets that settle an owed vow; checkupGHM WARNS (never faults) on unstamped verdict
  pages and on files metabolism says nothing reads; verifyGHM or the checkup warns on manual.py gone; factory.line
  prints `ghm factory add` commands for the bus's "factory" items (filing issues by itself only with an explicit
  --yes: Max did not ask for tickets that open themselves).
- Never fake a link: a name in a comment or docstring does not count, and a reviewer will look.
Change no consumer's default behaviour beyond showing the new part. Each keeps its exit codes and CONTRACT.md rows
(`python -B workshop/bench/surfaceGHM.py` must hold; a row whose output changes on purpose follows CONTRACT.md
"Changing the surface on purpose").
