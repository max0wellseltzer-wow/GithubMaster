---
name: stale-checkout-rescue
description: Moves a checkout on old, diverged history to the current tip without losing anything. Use when installed copies 'differ', status shows ahead and behind by hundreds, hooks act like old code, or before a reset.
---

# Stale checkout rescue

A checkout left on an old branch keeps running old hooks and old installed copies, and health checks blame the
files, not the checkout. Moving it is a reset: the one step that can lose commits and edits. So: look first, keep
what only lives here, ask, move the gentlest way, put the owner's edits back, check.

## 1. Look (read-only)

```bash
git -C <checkout> status -sb                                   # branch, ahead/behind, uncommitted files
git -C <checkout> branch -r --contains HEAD                    # empty: HEAD's commits are on no remote
git -C <checkout> rev-list --left-right --count origin/<default>...HEAD
git -C <checkout> worktree list                                # other worktrees share its refs and stash
```

Compare a warned file with its source on the target (`git show origin/<default>:<path> | cmp - <installed copy>`):
if the target holds the same as the source, the checkout is the cause, not the file.

## 2. Ask

Say what you found and what moving changes: the commit it moves to, the commits that only live here (count), the
uncommitted files you will keep. Wait for a yes. A reset is not undone by a later message.

## 3. Keep, then move

Keep a copy of the owner's edits first, whatever way you move:

```bash
B=<scratch>/rescue; mkdir -p $B
git -C <checkout> diff > $B/uncommitted.patch                   # every tracked edit, as a patch
for f in $(git -C <checkout> diff --name-only); do mkdir -p $B/$(dirname $f); cp -p <checkout>/$f $B/$f; done
```

Then move the gentlest way that works. Each step leaves the old branch, and so its unpushed commits, in place:

1. Switch to the target's branch and fast-forward it. The old branch stays as it was, so nothing needs a backup:
   ```bash
   git -C <checkout> switch <default>            # git carries the uncommitted edits along when it can
   git -C <checkout> merge --ff-only origin/<default>
   ```
   No local `<default>` yet: `git -C <checkout> switch -c <default> origin/<default>` (or `--track`).
2. `switch` refuses because an edited file differs between the two commits: put the edit aside by copy (it is
   in `$B`), `git -C <checkout> checkout -- <file>`, switch, then copy the file back.
3. Only when the checkout must stay on the SAME branch name and that branch holds unpushed commits: make a
   backup ref first (`git -C <checkout> branch backup/<branch>-<short sha> HEAD`), then
   `git -C <checkout> reset --hard <target>`. A permission system often refuses `reset --hard`: then stop,
   report what is ready, and ask. Never reach the same result another way (`update-ref`, `checkout -B`).

Untracked files survive all three. Files the owner never commits (a local preset, notes) go back exactly as they
were and stay uncommitted.

## 4. Check

- The health check again: the old warnings are gone. New ones are named, not fixed in passing.
- `git status --short` shows the kept edits and nothing else.
- The old HEAD is still reachable: its old branch, or `backup/...` if step 3.3 made one.

## Report

```
CHECKOUT: <path>   WAS: <sha> (<ahead/behind>, on a remote: yes|no)   NOW: <sha>
OLD HEAD: kept on <its branch | backup/<name>>   KEPT: <files put back, still uncommitted>
WARNINGS: before <n>, after <n> (<what remains and whose it is>)
```

## Rules

- Never reset without the owner's yes and a backup ref for commits that live only here; prefer a switch.
- Never commit, stash or drop the owner's uncommitted files to make the move easier.
- Never delete the backup branch; the owner decides when it goes.

## When

Move a checkout that sits on old, diverged history (installed copies "differ", ahead N behind M, its HEAD on no remote) to the current branch tip without losing anything - a backup ref first, the owner's uncommitted files kept, then a check that the warnings are gone. Use whenever a doctor or health check says installed files differ from their source, git status says ahead and behind by hundreds, hooks act like old code, or before resetting any checkout that holds commits or edits nobody pushed.
