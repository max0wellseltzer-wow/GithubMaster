---
type: decisions
date: 2026-12-18T01:57:55Z
generated: { by: claude-code, at: 2026-12-18T01:57:55Z }
verified:
sources:
stale_after: 
replaces: memory/decisions/2026/2026-12-14_1855_prs-open-ready-and-merge-after-the-readiness-check.md
---
# Merge it yourself when Max asked and you recommend it

Max, 2026-12-18: 'when you can do it yourself and I have asked for it and you recommend doing so you always need to merge yourself however you recommend we do so.' Then: 'that is for all githubmaster sessions not just you'. Every session: once Max has asked for the work and you recommend merging, merge the PR(s) yourself (merge commits; resolve conflicts by merging the base in; overlapping PRs merged in the order you recommend). Do not hand the merge back to Max. Still first: the readiness check from 2026-12-14 (tests/verify pass on the head, no conflict, CI green or a red shown not to be the PR's). Widens the 2026-12-14 rule; never a force-push or a push to main.
