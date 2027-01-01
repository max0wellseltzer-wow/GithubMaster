Sweep the undone pile into evidence and one decision menu. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found, so you do not re-read it:
- The run of 2026-12-31 sorted the pile: 94 unsorted or unchecked items to 3, all three really open. Its decision menu for Max is
  in workshop/agents/reports/undone-sweeper.md. The counts below are from before that run.
- UNDONE.md (93 KB): Waits on Max 165, A session could do it 199, Not sorted 36, Probably done 58, from 195 cards.
- Many waits look settled. Close one only with hard evidence (a merged PR, a commit, Max's dated words); every other
  "looks settled" goes to the menu for his yes or no. Examples: "Merge the five draft PRs (forge#14, ember#4, deck#129,
  deck-lab#8, GithubMaster#409)"; "Reply remove archived" (workshop/archived is off master now, kept on the branch
  archive/workshop-archived); "#332 has since merged". Repos other than GithubMaster (deck, brain, forge, ember,
  Autotrade) were not readable with this token. Mark those items "other repo" and do not guess.
- PR-STATE.tsv beside UNDONE.md holds PR states from the last collect. Refresh the GithubMaster rows with gh first.
- ASKED.md lists 14 asks answered partly or not, each with a next line. A wait that matches one is that ask: link it.
