---
name: duplicate-pr-sweep
description: Keeps the best of duplicate open PRs and closes the rest once it lands. Use when several sessions fixed the same bug or red check, or PRs have near-identical titles or files.
---

# Duplicate PR sweep

Sessions that see the same red check fix it in parallel. On 2026-12-15 three PRs (382, 383, 384) each fixed the
same Windows failure in the same two files.

1. List each candidate PR's files: `gh api repos/O/R/pulls/<n>/files --jq '.[]|"\(.filename) +\(.additions)-\(.deletions)"'`.
   Same files, similar counts: read the patches (`--jq '.[].patch'`).
2. Pick one to keep, by evidence, not by age:
   - the more robust fix (here: a hook run by its full path beats one that depends on the current folder);
   - the one with extra value the others lack (382 also carried a handoff note);
   - its current head proved by the local gate (`queue_status` in the merge-queue skill, or `hookkit.proved(top, head)`:
     a line in the clone's `.git/info/ghm-proved.txt` for that tree). GitHub Actions runs nothing on Max's repos
     since 2026-12-31, so a green GitHub check is not there to look for.
3. If the base already holds the fix (a PR merged meanwhile), every remaining duplicate is superseded.
4. Close each duplicate only after the kept fix is merged or the owner said so. Leave one comment each:
   `Closing: the same fix (<what>) landed on <base> through #<n>, so this PR now only conflicts with it.`
   End the comment with the repo's attribution footer, if it has one.
5. A duplicate with something extra (a note, a test the kept one lacks): port that piece first, then close.

Never close a PR whose branch is younger than an hour without asking: its session may be mid-push.

## When

Find open pull requests that fix the same thing (the same files, the same hunks), keep the best one, and close the rest with a one-line reason once the kept fix has landed. Use when several sessions worked on the same bug or red check, or the census shows PRs with near-identical titles or file lists.
