---
name: census
kind: check
does: Sort every open PR into DONE, ONE MORE PASS, LIVE or STALE, with one next step each.
in: goal
out: census.md
cost: 1
---
Goal: {goal}.

Run `python {{GHM}}/loadout/skills/fleet/pr-census/pr_census.py OWNER/REPO` (the repo's `git remote get-url origin`
names OWNER/REPO). Before trusting a red check, compare it with the base branch's own checks: one bug on the
base turns many PRs red at once. Look at file lists for PRs that fix the same thing.

Write {dir}/census.md: the four lists, one line per PR (number, title, the facts, the next step), and any
PRs that look like duplicates of each other.
