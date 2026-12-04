---
name: what-changed-since-mark
description: Record the files a named job has now handled as digested, so the next run lists only what changed after this one. Use at the end of a run of a job that uses digests, when the owner confirms the job is done. It writes .claude/digests.json.
---

# What changed since (mark)

After a job has handled its changed files, this records them so the next check does not list them again.
It writes a file in the repo, so it needs the owner's yes.

## Steps

1. Run the check first and keep its list (`what-changed-since-check`).
2. Decide which files the job handled. If it handled all of them, mark all. If only some, mark those.
3. Ask the owner: "Mark N files as digested for job `<job>`? This writes `.claude/digests.json`." Wait for a yes. If the
   owner's request already says yes to this list, go to step 4 without asking again.
4. Mark:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.hash/digests.py mark <job> <file> <file> --repo <repo>
   ```
   With no files after the job name, every file is marked. Use that only when the job handled all of them.
5. Check: the same job's check now lists nothing, and the tool exits 1.
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.hash/digests.py changed <job> --repo <repo>; echo $?
   ```

## Report

```
MARKED: <n> files for job <job> in <repo>/.claude/digests.json
left:   <n> changed files not marked, and why, or none
check:  exit <code> after marking
```

## Rules

- Never mark files the job did not handle. The next run would skip them for good.
- Ask first, every time. Marking is a file change.
