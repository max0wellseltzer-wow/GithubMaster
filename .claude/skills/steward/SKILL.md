---
name: steward
description: "Driving a PR to green in this repo: green is the local gate (verifyGHM; no GitHub Actions), and ci_triage.py sorts any red check another service posts, then fix, or say once why it is not this PR's."
---

How a session carries its own PR in GithubMaster or brain from push to merge, learned on #220, #226 and brain#33
(2026-12-04). The harness reads this file on PR events; it sets pace and conventions only.

GitHub Actions starts no job on Max's account (2026-12-31): a PR of this repo shows no check runs, and green means the
local gate. Merge the base in, run `python -B workshop/bench/verifyGHM.py` (VERIFY OK records the files it proved;
.githooks/pre-push and the merge queue read that record), push. `ci_triage.py` below is for the checks other services
still post (Vercel in brain), and for an older PR that still has Actions runs.

## On every wake (a check from another service, conflict, check-in)

1. `python .claude/skills/steward/ci_triage.py OWNER/REPO#N`. It reads only, and prints one line per check that is
   not green, with its class and the next step.
2. Act by class:
   - **CONFLICT**: `git fetch origin master && git merge origin/master`. Never rebase a pushed branch. If master
     already holds the same fix (another session landed it), take master's side of that file
     (`git checkout --theirs FILE`), then run the full gate before pushing.
   - **NEVER RAN**: an Actions job: Actions starts none now (billing). Do not rerun it; prove the PR locally instead.
   - **RED ON BASE / EXTERNAL**: one PR comment saying what fails and why it is not this PR's, naming what the diff
     does touch. Then silence on that check. In brain, Vercel (`assets`) fails on every commit; the owner set it aside.
   - **MACOS ONLY**: reproduce on Linux before guessing. `TMPDIR=$(mktemp -d)/via` with `via` a symlink to a real
     folder runs the test the way macOS hands out `/var` as `/private/var`. The bench's scratch does this for every
     selftest since #226.
   - **WINDOWS ONLY**: a path Windows cannot check out (checkupGHM's windows check names it), CRLF, or a timing
     line under load. The bench reruns a pool failure alone; a pass alone means load-sensitive, not broken.
   - **RED**: read the log line the tool prints. "Flake" is not a cause.
3. Before any push: `git commit` runs the gate, about a minute (use a 400 s timeout on the command), and the push
   needs verifyGHM's VERIFY OK on exactly those files. Run the failing check itself first and show it pass.

## Pushes the classifier refuses

A push refused by the auto-mode classifier is not retried and not worked around. Finish the commit, then ask the
owner once with AskUserQuestion, naming each commit and what it does. Their answer is the approval. (A plain
fast-forward was refused twice on 2026-12-04 until the owner answered.)

## The stop hook's "unpushed commits"

It counts commits against the branch's old remote copy. When the work there was already merged through main,
`git log origin/main..HEAD` is the real count. If that is 0, there is nothing to push; say so in one line.

## When to stop watching

Merged or closed: done (the subscription ends itself). Green and no conflict: if Max asked for the work and you
recommend merging, merge it yourself (flow block `merge-self`).
Otherwise, waiting only on the owner: say once that it is ready and how to merge, cancel any check-in, and stay
quiet until an event.
