---
name: plan-vs-git
description: Before calling a plan ready, check every item it calls to-build or ready against git - is its branch already an ancestor of the base (LANDED), still ahead (OPEN) or gone (MISSING), and does each defect still show at its file and line (OPEN) or is it fixed (GONE); it also reads a PR's merge state from gh and a pattern in a file git does not track, such as settings.json. Use this whenever Max asks if a plan is ready to run, before a build session starts from a plan, when a plan's State section is older than a day, or before acting on or re-posting a to-do list from an earlier session. Pairs with plan-closure, packet-claim-verify, referent-check and status-honesty.
---

# plan-vs-git

Learned on 2026-10-17. Max asked "Is the following plan ready to be executed?". The plan listed five fix branches as "ready, not
landed" and a BRACE package to "type verbatim". A check against git showed all five branches were already ancestors of
their bases, and `brace/` was already on main. Running the plan as written would have rebuilt landed work. The check
took one command per item. Reading the plan's prose would never have caught it.

## The tool

`plan_vs_git.py`, stdlib only (the `pr` kind calls `gh`), `--selftest` 13/13.

```
python plan_vs_git.py items.json     # one line per item: LANDED / OPEN / GONE / MISSING with evidence
python plan_vs_git.py --selftest
```

There are four item kinds:
- `branch` (repo, branch, base): is the branch an ancestor of its base?
- `defect` (repo, ref, path, pattern): does the line that shows the bug still exist? An OPEN result prints the
  file:line, so the plan can cite it.
- `pr` (gh_repo, number): merged (LANDED, with the merge sha), open (OPEN), closed unmerged (GONE).
- `file` (path, pattern): like `defect`, but reads the file on disk now, for files outside git such as
  `~/.claude/settings.json`.

## How to use it

1. List every item in the plan's State and open-items sections as JSON. Use the remote refs (`origin/...`) and run
   `git fetch` first.
2. Run the tool. Every LANDED item comes out of "to build" and is cut to a pointer to its commit. Every GONE defect is
   marked fixed, with the sha that fixed it.
3. Put the OPEN items' file:line into the plan's open-items table.

## Re-checking an old to-do list

Learned on 2026-10-27 (session 354b5502). The to-do list from session 22b0013f (2026-10-26) was about to be acted on
as written. Checked item by item, many "open" items were already done: PR #58 had merged as f31c0d18, the branches
on it were archived, and the 8 skills it named were fixed in d7c408c. The whisper hook it placed at settings.json
L783 was at L1274. Its lint numbers (178 against 3912) came from two different rulers. The corrections went to
#41 as comment 6435834529.

1. Turn each item of the old list into an item line: `pr` for a PR, `branch` for a branch, `defect` or `file` for
   a bug or a settings entry.
2. Run the tool. LANDED and GONE items leave the list with their evidence; OPEN items stay with their file:line.
3. Hand items that name a pid, a sha, a line number or a count to referent-check, which asks whether the thing
   still is what the list says it is.
4. Post the corrected list, not the old one.

Real run 2026-10-27: PR #58 LANDED (merged as f31c0d18); `whisper_gate.py` in settings.json GONE (removed that
day); the `"moment-whisper"` override OPEN at settings.json:710.

## Limits

- It checks ancestry and text, not behaviour. A LANDED branch can still be broken on its base, and the project's check
  says that.
- A defect pattern that was reworded reads GONE. Pick a pattern the fix must remove.
- A `file` item reads the file as it is at that moment; a job that rewrites the file can change the answer.
- A `pr` item that gh cannot reach (no login, no network) reads MISSING with gh's own error line.
