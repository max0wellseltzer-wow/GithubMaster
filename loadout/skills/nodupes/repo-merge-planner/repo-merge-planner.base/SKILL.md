---
name: repo-merge-planner
description: Plans merging two repos as a decision menu of differing files, same-job and twin names. Use before merging repos or folders, or asked 'what would a merge take'. Moves nothing.
---

# Repo merge planner

Merging two repos is many small choices: which copy of a file to keep, which of two same-job files to drop, which
names clash. This plan lists them, one decision per item, before anything moves. It changes nothing.

## Steps

1. Pick the two folders: `<carries-on>` is the one worked in afterwards, `<other>` is kept whole as the archive.
2. Run the planner, and write its page to a file outside both folders:
   ```bash
   python3 -S -B {{GHM}}/loadout/mergeGHM.py <carries-on> <other> --out <page-file>
   ```
   `--files` lists every path instead of counts. The planner refuses (exit 1) while either folder holds work its
   commits lack: uncommitted files, stashes, branches, worktrees. Report that refusal with its list.
   The `hygiene` check (`pre-merge-hygiene`) shows the same list first.
3. Read the page. Turn each section into one decision for the owner, with its options:
   - `choose`: keep the carries-on file, keep the other, or keep both under new names
   - `same job`: keep one; never carry both
   - `twin name`: rename one side (`renameGHM` plans it)
   - `comes over`, `stays`, `Max's`, `unseen`, `off this PC`: a fact to confirm, not a choice
4. Report in this shape:
   ```
   MERGE PLAN: <carries-on> <- <other>
   refused: <reason> | none
   choices: <count> (<count> choose, <count> same job, <count> twin name)
   1. <item> : keep <A> | keep <B> | both renamed
   facts:   <count> to confirm
   page:    <page-file>
   ```

## Rules

- The planner and this plan change nothing. Moving files is a later step, after the owner has made each choice.
- The page must not be written inside either folder.
- A `stays` record chain cannot be joined; say so, and keep it with its own repo.

## When

Plan a merge of two repos as a decision menu - each file that differs, each same-job pair, each twin name, what comes over and what stays, with a choice for each item. Use before merging two repos or folders, or when someone asks what a merge would take. Writes a page to a file outside both folders; moves nothing.
