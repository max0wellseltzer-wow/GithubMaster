---
name: pr-census
description: Sorts every open PR into DONE, ONE MORE PASS, LIVE or STALE with a next step. Use when asked which sessions or PRs are "basically done", what is stale, or "what to merge next".
---

# PR census: which sessions are basically done?

One call, read only:

```
python {{GHM}}/loadout/skills/fleet/pr-census/pr_census.py OWNER/REPO [--base master] [--live-hours 2]
```

| Class | Means | Next |
|---|---|---|
| DONE | clean, current with the base, no red check | mark ready if draft; merge only after the repo's readiness check (`merge-queue`) and the owner's ask |
| ONE MORE PASS | behind the base, or a red check | merge the base in; for red, read the log and find the root cause |
| LIVE | the tip is younger than `--live-hours` | another session is likely on it: leave it, or ask the owner first |
| STALE | conflicts, or far behind and untouched for 2+ days | `stale-branch-update`, or close it if master already holds the same fix (`duplicate-pr-sweep`) |

## Read the census with care

- **A red check is often the base's, not the PR's.** On 2026-12-15 four PRs were red on Windows only, from one
  bug on master. One fix on master and a base merge into each turned all four green. Compare with the base's own
  checks before fixing anything in the PR.
- **Behind is not stale.** Master moved 71 commits in 12 hours that day. A clean PR far behind needs one base merge.
- **Several PRs can fix the same thing.** Three did (the Windows fix). Look at the file lists before merging any.
- The census is a snapshot. A session can push between the census and your action: check the branch tip again
  before you push to it.

Report to the owner as three short lists (done, one more pass, stale), one line per PR, each with its next step.

## When

Sort every open pull request of a repo into DONE, ONE MORE PASS, LIVE or STALE from its merge state, commits behind the base, check runs and the age of its branch tip, with one next step each. Use when the owner asks which sessions or PRs are basically done, what is stale, or what to merge next.
