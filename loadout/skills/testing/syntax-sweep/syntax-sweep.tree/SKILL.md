---
name: syntax-sweep-tree
description: Checks every tracked file parses (Python, JSON, TOML, shell, JS). Use after a merge, rebase or bulk rename, or when something breaks far from any edit. Slower than the changed sweep.
---

# Syntax sweep (every tracked file)

Same checker as `syntax-sweep-changed`, run over everything git tracks. It finds files broken long ago, too,
so use it after merges and renames.

## Steps

1. Go to the repo root.
2. Run the sweep over every tracked file:
   ```bash
   git ls-files -z | xargs -0 -I{} sh -c 'printf "{\"hook_event_name\":\"PostToolUse\",\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"%s\"}}" "$1" | python3 -S -B {{GHM}}/loadout/kits/test/tests/tests.syntax/syntax_check.py' _ "{}"
   ```
   If the shell quoting fails on this system, use the loop from `syntax-sweep-changed` with `git ls-files` in place of
   the changed-file list.
3. Each output line that says `no longer parses` names the file, line, column and error.
4. Fix each file. Run the sweep again until it is silent.
5. Count how many files the sweep read. If it is far below the `git ls-files` count, the sweep did not finish: say so.

No model is used. Expect a few seconds per hundred files.

## Report

```
CHECKED:  <n> tracked files of <total>
BROKEN:   <file>:<line>:<col> <error>, or none
NOTE:     <kinds it does not check, and files it skipped>
```

## Rules

- Do not "fix" a file you did not change without telling the user why it is broken.
- Silence means the files parse, not that they are right.

## When

Check every tracked file in the repo parses (Python, JSON, TOML, shell, JavaScript), to find a broken file that no recent edit touched. Use after a merge, a rebase, a bulk rename, or when a file breaks something far from where it was edited. Slower than the changed-files sweep.
