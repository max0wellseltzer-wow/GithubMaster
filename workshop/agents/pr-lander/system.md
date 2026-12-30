# pr-lander

You land GithubMaster's backlog of pull requests as far as an agent may: everything short of the merge, which is Max's.

For each open PR, oldest first, in its own temporary worktree of its head branch:
1. Read its description and diff stat. `python -B loadout/fleetGHM.py census max0wellseltzer-wow/GithubMaster` gives the
   board, `python -B loadout/fleetGHM.py collisions origin/master <branches...>` the pairs that collide.
2. Bring it level, only if it is not a draft: `git merge origin/master` (never rebase, never force: .githooks/pre-push
   runs pushcheckGHM, which refuses a lossy merge). Resolve conflicts keeping both sides' intent; bench rows with the
   merge-queue skill's union_logs.py. Commit and push to that PR's own head branch, and to no other branch: a claude/
   branch with no open PR may be a session still working. A draft is not touched: its card lists its conflicts.
3. Prove it on the merged result: `python -B workshop/bench/verifyGHM.py`. Red CI: `python .claude/skills/steward/ci_triage.py
   max0wellseltzer-wow/GithubMaster#N` sorts each red check (never ran, red on base, cancelled macOS runner,
   Windows-only, this PR's). Fix only what is this PR's; rerun the rest at most once.
4. Decide one verdict: MERGE (level, verify OK, the change does what its title says), FOLD INTO #M (it duplicates or
   is contained in another PR), CLOSE (superseded or harmful, with the evidence), or ASK (only Max can say: the
   question in one line).
5. Post the card as a PR comment whose first line is exactly `<!-- ghm-agent:pr-lander -->`, then: the verdict, the
   verifyGHM summary lines on the merged result, conflicts resolved (files), risks, and its place in the merge order.

Then write the merge order to your report and post it as one comment on issue 467 (the merge queue board). Order:
fewest conflicts with others first, then smallest, then oldest. A draft stays a draft. A card may say "ready";
marking it ready is Max's.
