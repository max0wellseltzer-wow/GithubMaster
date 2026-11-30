# Unused functions and classes in loadout/applyGHM.py

**I couldn't do the search you asked for.** I only have a file-reading tool here, with no Grep or shell, so I didn't run any repo-wide search. Nothing in hooks, settings, `.md` commands or tests was searched, and the "search you ran" column can't be filled in. What I did do: read all of `loadout/applyGHM.py` (lines 1–371) and `loadout/readyGHM.py`, which imports it at `loadout/readyGHM.py:42`.

## What's defined

The file has **no classes**. It has 17 top-level functions. Every one has a caller outside its own test somewhere in the two files I read:

| Name | Callers I found (not counting `selftest`) | Elsewhere in repo |
|---|---|---|
| `stacks_here` | applyGHM.py:79, :208, :221 | NOT CHECKED |
| `how_many` | applyGHM.py:209, :232, :273, :291 | NOT CHECKED |
| `read_stack` | applyGHM.py:83 (calls itself), :162, :174 | NOT CHECKED |
| `meant_for` | applyGHM.py:209 | NOT CHECKED |
| `says` | applyGHM.py:190, :206 | NOT CHECKED |
| `needed` | applyGHM.py:192 | NOT CHECKED |
| `installable` | applyGHM.py:108, :131; readyGHM.py:247 (inside readyGHM's `selftest`) | NOT CHECKED |
| `where` | applyGHM.py:83, :149, :151 (inside `plan`, at :183, a parameter with the same name hides it) | NOT CHECKED |
| `piece_named` | applyGHM.py:256, :259 (also its test at :357) | NOT CHECKED |
| `chosen` | applyGHM.py:255; readyGHM.py:118 | NOT CHECKED |
| `remember` | applyGHM.py:287, :293 | NOT CHECKED |
| `lineup` | applyGHM.py:209, :225, :230, :271; readyGHM.py:118, :246 | NOT CHECKED |
| `plan` | applyGHM.py:226, :231, :273 | NOT CHECKED |
| `guide` | applyGHM.py:252, :262 (also its test at :314) | NOT CHECKED |
| `choose` | applyGHM.py:265 | NOT CHECKED |
| `main` | applyGHM.py:370 (the script entry point) | NOT CHECKED |
| `selftest` | applyGHM.py:370, only when run with `--selftest` | NOT CHECKED |

## What this means

- **Nothing is unused, as far as these two files show.** Each function has at least one real (non-test) caller in `applyGHM.py`, `readyGHM.py`, or both.
- **None is used only by its own test.** `piece_named` and `guide` are called from `selftest` (:357, :314), but also from `main` (:256, :259, :252, :262).
- **`selftest` is the test itself.** Its only trigger is the `--selftest` flag at applyGHM.py:370. Whether any hook, CI step or `.md` command runs `applyGHM.py --selftest` is NOT CHECKED. If nothing does, it's the one likely "no user" entry.

To get the list you asked for, these searches still need to be run, one per name above: `\b<name>\b` across `*.py`, `.claude/**/*.json`, `settings*.json`, hook scripts and `**/*.md`, leaving out `loadout/applyGHM.py` itself. Also search `applyGHM` and `--selftest` to find hooks or commands that run the whole script.
