Looking only at what would break: the report proposes no code edits, so applying it as written changes nothing that has callers. Its facts mostly check out, but one of its risks is overstated.

## What the report proposes

There is nothing to apply as a code change. The report summarises a merge, and its only outputs are:
- A changelog line (`6bcf6d5e.md:15`). Text only, no callers.
- An implied fix: update the stale "not measured yet" wording in `cs-long-five.json:3`.

If someone did edit that wording, it would only touch the `"for"` text field (`loadout/presets/experiments/cs/cs-long-five.json:3`). The `pieces`, `env` and `settings` lists sit apart from it (`:4-46`). I could not search for code that reads `"for"`, so whether anything parses that string is NOT CHECKED. It reads as a plain description, so a wording change is unlikely to break anything.

## Claims checked against the files

- **The 4/5 vs 4/5 tie holds.** lean-long is right at `exams.txt:993,997,999,1001` and wrong at `:995`. cs-long-five is right at `:994,996,998,1000` and wrong at `:1002`.
- **The cx-ceiling row is quoted correctly.** It shows 0/1 right, 28,967,575 tokens, 2779 s and $5.02 (`exams.txt:1022`).
- **The preset contents are correct.** The five pieces are at `cs-long-five.json:23-27` and "not measured yet" is at `:3`.
- **One citation is off.** The report puts the sq-fix rows at `exams.txt:1022-1029`. They actually run from `:1026` to `:1040`, which is where its "03:27–07:03" range ends (`:1040` is at 07:03). The compact-exam rows are at `:1022-1025`.

## The "out of time order" risk is overstated

The report says the 03:27 rows after the 13:30 row are a new hazard for any "latest run" logic (`6bcf6d5e.md:9`). But the file was already out of order before this merge:
- `exams.txt:1002` is at 16:32, and the very next line, `:1003`, is at 07:29.
- `exams.txt:1040` is on 2026-11-30, and `:1041` jumps back to 2026-11-25.

So any code that assumed the file was sorted would already be wrong, and this merge adds no new way to break it. Whether `benchGHM.py` depends on row order: NOT CHECKED (I did not read it). The `benchGHM.py`/`ledger.py` changes and whether `usage.txt` is valid are also NOT CHECKED, both by the report and by me.

## Net

Nothing breaks if this report is applied. To tidy it up, fix the `1022-1029` citation and lower the ordering risk from "new hazard" to "the file was already unsorted."

VERDICT: 4 keep
