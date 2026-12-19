## What would break if the file's changes were applied

**Nothing would break, because the file proposes no code edits.** It is a commit summary. Its only concrete output is the changelog line (`2fdd97ac.md:18`). That is plain text with no callers, so applying it cannot break any import, test or command.

The "Risky or half-done" section raises problems but never says how to fix them. It names no target text for `.claude/preset.md`, gives no new README entry and gives no new `under.py` logic. So there is no change whose callers I could trace. If someone acted on those notes anyway:

- **Fixing preset step 6:** the open trial row says the librarian now lives under `.claude/skills/librarian/fi…`, cut off at `workshop/lab/trials/githubmaster.md:23`. The file gives no exact new path. NOT CHECKED: whether `.claude/skills/librarian/find.py` exists. If the fix points at a wrong path, the `docs: .claude/preset.md` trial stays open and `main` keeps returning 1 (`workshop/lab/labGHM.py:224`, `:230`).
- **Regenerating `contest.md`:** this would change only the `saw` column. `under.py:9` rounds only the text it reports; the pass test `value < float(limit)` stays unrounded. So no held line would flip to open.
- **Adding `docs`/`task`/`bench` to the `--list` test** (`test_lab.py:109`): `listing()` builds its entries from the `*.py` files in each folder (`labGHM.py:197-200`). Adding the names is safe only if those files are where the summary says. `probes/docs.py` exists and I read it; NOT CHECKED for `task.py` and `subjects/bench.py`.

## Are the file's claims accurate?

- **Correct:**
  - `githubmaster.md:5` does say 14 of 15 held, and the open row is `.claude/preset.md` (`:23`).
  - `labGHM.py:230` does return 1 when any line fails.
  - `labGHM.py:63-80` and `:186-191` match the incidents-reading description.
  - `under.py:9` does round to 4 digits.
  - `contest.md:9` does show the unrounded cost `0.020809200000000003`, and all 6 lines held (`contest.md:5`).
  - `test_lab.py:109` does leave out `docs`, `task` and `bench`.
  - `docs.py:17` does depend on `loadout/checks/docs/docs.commands/docs_commands.py`.
- **One wrong line number:** the file says step 6 is at `.claude/preset.md:6`. Line 6 is actually step 5 ("New task: /clear"). Step 6, the `brain/skill-library/librarian/find.py` line, is at `.claude/preset.md:7`.
- NOT CHECKED: the README line ranges, `task.py`, `subjects/bench.py`, the trial `.txt` files, `hidden/` and `test_lab.py:280-357`.

Under this lens there is nothing to break. The only flaw is the off-by-one citation.

VERDICT: 4 keep
