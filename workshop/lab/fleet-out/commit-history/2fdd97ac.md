**Summary:** The lab gained four plug-ins (`docs`, `task`, `bench`, and incidents-file reading) plus two new trial files. One runs GithubMaster's tools on an outside repo; the other has stacks compete on the same task.

## What changed and why
1. **New plug-ins.** A `docs` probe checks every command named in a committed `.md` file (`workshop/lab/probes/docs.py:20-32`). A `task` probe has a real session do some work and records cost, tokens and turns (`workshop/lab/probes/task.py:20-28`). A `bench:` subject rebuilds the bench's own workspace (`workshop/lab/subjects/bench.py:16-30`). `labGHM.py` can now read `workshop/bench/incidents.txt` directly as a trial file and writes the report to `<name>-lab.md` (`workshop/lab/labGHM.py:63-80`, `:186-191`).
2. **Two new trial files.** `tools-on-any-repo.txt` runs `docs:`, `mutate.flip` and `first_bad` on pallets/markupsafe. It plants a breaking commit that `first_bad` must find (`trials/tools-on-any-repo.txt:6-9`). `contest.txt` gives the plain, lean and quality stacks the same task, then runs a test kept in `hidden/` (`trials/contest.txt:7-12`, `hidden/markupsafe_strip_and_escape.py:11-22`).
3. **Why:** to test GithubMaster's tools on a repo that has nothing to do with it, to compare stacks by cost and pass/fail, and to replay the bench's incidents without keeping a second copy (`README.md:84-99`). There are new no-network tests for each new piece (`test_lab.py:290-357`).

## Risky or half-done
- **One known problem is still open.** `trials/githubmaster.md:5` says **14 of 15 held**. The open line is `.claude/preset.md`, and the cause is still in the file: step 6 names `python3 brain/skill-library/librarian/find.py` (`.claude/preset.md:6`). Because of that, `githubmaster.txt` makes the lab exit 1 (`labGHM.py:230`). This finding is also missing from the README's "Found by the lab so far" list (`README.md:76-82`).
- **The contest report may be out of date.** `judges/under.py:9` now rounds to 4 digits, but `contest.md:9` shows `cost 0.020809200000000003`, unrounded. It looks like the report was made before the `under.py` change. NOT CHECKED: I didn't see the diff, so I can't confirm that the one-line change to `under.py` was the rounding.
- **The contest doesn't separate the stacks.** All 6 lines held (`contest.md:5`), so all three stacks passed. Only the costs differ (0.0144 to 0.0257).
- **"No session could read it" is a bigger claim than the code supports.** The hidden test is only outside the copy's folder (`README.md:97-98`, `task.py:6-7`). NOT CHECKED: whether the session is actually blocked from reading files by absolute path.
- **Tests:** `--list` coverage doesn't check for `docs`, `task` or `bench` (`test_lab.py:109`). The shipped-trials parse test is skipped on Windows (`test_lab.py:280`). The `bench` subject is only tested with a bad name (`test_lab.py:315-317`).
- **Cost:** `contest.txt` and the incidents replay start real sessions and spend tokens (`contest.txt:3`, `README.md:89`).
- NOT CHECKED: the old content of the files that were only partly changed (`githubmaster.md`/`.txt`, `labGHM.py`, `README.md`), and whether `loadout/checks/docs/docs.commands/docs_commands.py` exists. `docs.py:17` depends on it.

## Changelog line
`lab: add docs, task and bench plug-ins and read bench incidents.txt as trials; new trials run GithubMaster's tools on markupsafe and compare stacks on one task with a hidden test (the contest spends tokens).`
