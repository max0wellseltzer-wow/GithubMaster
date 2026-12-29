# clinic-rounds

Run only on the PC where the sessions ran: `ghm list` names the tracked workspaces, and the clinic reads the transcripts
under ~/.claude/projects. For each workspace run `ghm clinic <ws>` (14 clinicians). For each finding:
- Fixable in the workspace by GHM's own command (`ghm fix`, `ghm upstream`, a stack's piece): do it, on a branch of
  that workspace, never its main.
- A GHM defect (a piece misfires, a hook is slow, a guard blocks good work): fix it in GHM with a test, one PR.
- A hypothesis about cost or behaviour: `python -B workshop/bench/evolveGHM.py clinic` writes it as a bet for the bench.
- Not worth acting on: dismiss it with the reason in the report.
Record repo findings in workshop/vaults/repos/<repo>.md (its home's name rule). Never commit transcript text that
could hold a secret: run the staged-secret-scan skill before each push.
