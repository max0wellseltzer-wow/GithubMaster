---
name: safe-rename-plan
description: Shows every use of a name before a rename, changing nothing. Use when the owner wants to rename a file, function, variable or word, or asks "what would a rename touch". Dry run only.
---

# Safe rename (plan)

A name is more than one place: the file that defines it, the code that calls it, the list that runs it, the
settings that point at it. The rename tool prints every place, sorted by what can be done about it, and changes
nothing without its `--do` flag. This is the dry run.

## Steps

1. Run the dry run from the repo, with the old and new names:
   ```bash
   python3 -S -B {{GHM}}/loadout/renameGHM.py <old> <new> --repo <repo>
   ```
   Add `--also <other repo>` to list another repo that names it. That repo is never changed from here.
2. Read the sections it prints:
   - `linked`: will change
   - `same word`: left alone unless `--all` is given
   - `<owner>'s`: a file the sessions are denied; never touched
   - `generated`: a page a program writes; run the program again instead
   - `may build it`: a line that could put the name together from pieces (`"do_" + word`) or spells it another way;
     never touched. Open each one: it breaks without an error if it does call the name
   - `elsewhere`: another repo; its own session does it
3. Report in this shape:
   ```
   RENAME PLAN: <old> -> <new> in <repo>
   will change: <count> linked place(s): <path>, ...
   left alone:  <count> same word | <count> owner's | <count> generated | <count> elsewhere
   needs a choice: <path> (same word), ... | none
   may break:   <path> (builds the name), ... | none
   next: safe-rename-apply, after the owner says yes
   ```

## Rules

- Dry run only here. Do not add `--do` in this version.
- The tool shows the usual ways to build a name, not all: a file name (`f"{thing}.py"`) or a name read from a table stays
  invisible. Say so, and list where it may be built.
- Ask the owner before the apply version runs. Show him the list in the report.

## When

Show every place a name is used before it is renamed (its files, the code that calls it, the settings that point at it), with nothing changed. Use when the owner wants to rename a file, function, variable or word across a repo, or asks what a rename would touch. Dry run only; the apply version makes the change.
