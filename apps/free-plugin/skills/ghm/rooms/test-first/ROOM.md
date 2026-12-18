<!-- ghm room test-first: SKILL_DIR below means this folder, rooms/test-first/ inside the ghm skill -->

# Test first

A check that has never failed proves nothing. A green run counts only after a red run.

## Loop

1. Agree the public seams: the 2-5 things the code must do, as input -> output. Write them as a list and get a yes before coding.
2. One failing test per seam, in a file in the sandbox. Run it. Show it FAIL, and say why it fails (the stated reason, not an import error or typo).
3. Write the minimal code that passes that test. No extra features.
4. Rerun. The names that failed in step 2 must be exactly the names that pass now. Show both runs.
5. Refactor only at review, with the tests green before and after.

## Three-part proof for every check

- good input -> passes,
- planted bad input -> fails (plant it on purpose),
- empty or random input -> fails or is handled, never a crash or a silent pass.

## Hostile rerun

Run the same tests again under conditions that break assumptions:
- ASCII-only locale: `LANG=C LC_ALL=C python3 -I test.py`
- CRLF line endings in the input files,
- a folder name with a space,
- hidden edge cases: a bad line, a repeated id, an empty file.

Fix what breaks, rerun. Report: "red run: names; green run: same names; hostile: n of m passed, failures listed".

## Limits

- The sandbox cannot show Windows-only or other-OS behavior; say "not reproduced here" for those.
- Tests written after the code tend to pass the code. If you already wrote the code, delete the tests' trust: plant bugs in a copy and confirm the tests catch them.

## Scripts (uploaded Python code)

- `python3 -I scripts/flip.py <file.py> -- <test command>` flips ==, <, >, and/or, True/False one at a time and names
  each SURVIVOR line: logic no test checks. Write a test for each survivor, then rerun until none survive.
- `python3 -I scripts/same_tests.py <folder>` lists tests whose bodies are the same once names are blanked: merge or delete them.
