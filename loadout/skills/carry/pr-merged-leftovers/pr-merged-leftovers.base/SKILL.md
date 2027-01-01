---
name: pr-merged-leftovers
description: Carries commits that missed a merged PR to the default branch safely. Use when a PR you were adding to is merged or closed, before pushing to such a branch, or on "did my last commit make it in?".
---

# PR merged with leftovers

A PR can merge while you are still pushing to its branch. GitHub merges the head it had at that moment; anything
pushed after sits on the branch and reaches nobody. Nothing warns you: the PR page just says merged.

## Steps

1. Read the PR (REST works where `gh pr` does not):
   ```bash
   gh api repos/<owner>/<repo>/pulls/<n> --jq '{state, merged, merge_commit_sha, head: .head.sha, base: .base.ref}'
   ```
   Not merged and open: nothing to do here.
2. Find what did not make it:
   ```bash
   git fetch origin <base> <branch>
   git log --oneline --no-merges origin/<base>..origin/<branch>
   ```
   Empty: everything is in. Say so and stop. Otherwise these commits are the leftovers. Quote them.
3. Carry them without rewriting history. Merge the base into the branch:
   ```bash
   git switch <branch> && git merge --no-edit origin/<base>
   ```
   The PR's merged head is already inside the base, so after this merge the branch is a plain fast-forward of
   the remote branch: an ordinary push works, no force. Do not rebase, reset or force-push to "clean it up";
   that is the step most often refused, and it is not needed.
4. Run the repo's fast checks on the merged result: the base moved since you last tested.
5. Push, then open a NEW draft PR with only the leftovers (the old one cannot be reopened once merged):
   ```bash
   git push origin <branch>
   gh api repos/<owner>/<repo>/pulls -f title="<what the leftovers do>" -f head=<branch> -f base=<base> \
     -F draft=true -f body="Follow-up to #<n>, which merged before these commits were pushed. ..."
   ```
   Check the diff against the base holds only the leftovers: `git diff --stat origin/<base>..HEAD`.
6. Move any watching (PR subscriptions, reminders) from the old PR to the new one.

## Report

```
OLD PR:    #<n> merged at <merge sha>, head <sha>
LEFTOVERS: <count>: <sha subject>, ...
CARRIED:   merged <base> into <branch>, checks <pass|fail>, pushed <sha> (fast-forward)
NEW PR:    #<m> (draft), diff <files>/<lines>
```

## Rules

- Never force-push, rebase or reset a branch to carry leftovers; merging the base is enough.
- A merged PR is never edited to hold new work; the follow-up is a new PR that names the old one.

## When

Catch commits that missed a pull request because it merged before they were pushed, and carry them to the default branch the safe way - merge the base in, push fast-forward, open a new draft PR. Use whenever a PR you were adding to turns out merged or closed, at any PR check-in, before pushing more work to a branch whose PR already merged, or when someone asks "did my last commit make it in?".
