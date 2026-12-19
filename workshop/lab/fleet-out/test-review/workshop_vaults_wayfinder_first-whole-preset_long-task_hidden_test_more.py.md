# Review of `hidden_test_more.py`

**Verdict:** All three parts can fail. None of them assert on a mock or assert nothing. I found one harness hole that lets a run pass with no checks at all, one oracle that follows the code under test, and several weaker assertions. The code under test (`stacks_with`, `program_counts`, `hooks_of`) is not in this checkout, so I judged each check against the spec in `long-cloud-exam.toml` and the existing helpers it relies on.

## Harness (lines 14, 82–87)

**Flag: it passes when nothing is checked.** `PARTS = set(sys.argv[1:]) or {"5", "6", "7"}` (line 14) accepts any word. Running `hidden_test_more.py 8` (or `"5 "`) skips all three `if "N" in PARTS` blocks and leaves `bad` empty. It then prints `MORE OK` and `CHECKS 1/1`, and exits 0 (lines 84–87).
- **Fix:** right after line 14, add `unknown = PARTS - {"5","6","7"}` and, if it is not empty, print it and `sys.exit(2)`.

## Part 5: `stacks_with` / `--stacks-with` (lines 22–44)

The expected answer comes from `read_stack` and `stacks_here` (line 26). Those are existing functions (`loadout/applyGHM.py:67`, `:75`), not the new one, and `read_stack` already follows `stack` lines (`applyGHM.py:83`). So the test checks the stack-include rule for real. For example, `fractal.base` sits in `recall` (`loadout/stacks/recall.txt:6`), and `swarm` pulls it in through `stack recall` (`loadout/stacks/swarm.txt:3`). The full path and the last part are both tested (line 30). An unknown word is checked for a non-zero exit and `REFUSED` (line 41). Any of these can fail.

Problems:

1. **Line 34 doesn't test "one a line".** `done.stdout.split()` splits on any whitespace, so `print(" ".join(names))` passes.
   - **Fix:** use `done.stdout.splitlines() != want(...)`.
2. **"Sorted" is never really tested.** `stacks_here()` already returns a sorted list (`applyGHM.py:68`). An implementation that walks it and never sorts still matches `want`.
   - **Fix:** for one call, swap in a reversed `stacks_here` (`apply.stacks_here = lambda: sorted(..., reverse=True)`), then check the result is still sorted.
3. **Line 36 can fail for a reason that has nothing to do with the code.** `next(...)` has no default. If every installable piece were in some stack, it would raise `StopIteration`, and line 43 would record that as a part-5 failure.
   - **Fix:** use `next((...), None)` and skip that check, with a note, when it returns `None`.
4. **The function itself is never tested on a non-piece.** Only the CLI is (line 40). An implementation where `stacks_with("no.such.piece")` returns `[]` and only `main` refuses still passes. The spec puts the refusal on the flag, so this is minor.
   - **Fix (optional):** add `try: apply.stacks_with("no.such.piece"); bad.append(...) except SystemExit as e: assert "REFUSED" in str(e)`.
5. **NOT CHECKED:** which stacks hold `checks/gate/gate.base`, and whether any stack lists a piece both directly and through `stack`. That second case would test de-duplication. I only read `lean.txt`, `recall.txt` and `swarm.txt`.

## Part 6: `program_counts` / `--programs` (lines 47–57)

**Flag: the expected answer follows the code under test.** The expected counts (line 50) are built from `ready.NEEDS` and `ready.PROGRAMS`. Those come from `read_table` in the same module the candidate edits (`loadout/readyGHM.py:48-61`, `:78`), and line 50 is in effect the one-line implementation itself. If a change to `read_table` broke how the needed-by column is read (dropping the `*` families, dropping a row), the expected answer would change with it and the test would still pass.

The line-by-line CLI check (line 54) and the order check (line 51) can fail, but only against that same shared data.

- **Fix:** build the expected answer separately, from `loadout/README.md` itself. Take the 5-cell rows of the first table (header at `loadout/README.md:17`). Then count, per program, `len(re.findall(r"`([^`]+)`", needed_by_cell))`. Today that gives `git 0`, `python 0`, `uv 2`, `graphify 2`, `rtk 1`, `claude 2`, `hc 1`, `obsidian 2` (`loadout/README.md:19-26`), which also covers the spec's "counts 0" case. Better still, also run `program_counts` on a small made-up table through `read_table`, so a parser bug shows up.

## Part 7: `hooks_of` / `--hooks` (lines 60–80)

This part is solid, and every check can fail:
- No settings file returns `[]` (line 65).
- The file is written with a byte-order mark (`utf-8-sig`, line 72).
- A prompt hook is left out (line 69).
- Order is checked across two events, two groups and several hooks (lines 69–73).
- The CLI output is checked line by line with tabs (line 77).
- The expected answer is written out by hand from fixed input, so it doesn't depend on the code.

Minor gap: `--hooks` on a repo with no settings is not tested. The spec implies empty output and exit 0.
- **Fix (optional):** before line 67, call `run("loadout/settings_merge.py", "--hooks", str(repo))` and require `returncode == 0` and empty stdout.

## Summary

| Test | Can fail? | Flag | Fix |
|---|---|---|---|
| Harness argv (l.14) | No, for an unknown part | Passes with nothing checked | Reject args outside {5, 6, 7} |
| 5 function | Yes | "Sorted" can't fail; `StopIteration` risk (l.36) | Reversed `stacks_here`; `next(..., None)` |
| 5 CLI (l.33–35) | Yes | `split()` hides the "one a line" rule | `splitlines()` |
| 6 (l.50–55) | Only against the module's own parse | Follows the code under test | Build expected counts from README.md directly |
| 7 (l.63–78) | Yes | None (minor CLI gap) | Optional no-settings CLI case |
