---
name: syntax-sweep-changed
description: Checks changed files still parse (Python, JSON, TOML, shell, JavaScript). Use before a commit, after many edits or a scripted rewrite, or when a parse error might hide.
---

# Syntax sweep (changed files)

Parses each changed file with the same checker the edit hook uses. Only files that no longer parse are reported.
Use `syntax-sweep-tree` to check every tracked file instead.

## Steps

1. Go to the repo root.
2. Run the sweep over the changed and new files (deleted files are skipped):
   ```bash
   { git diff --name-only HEAD; git ls-files --others --exclude-standard; } | sort -u | while IFS= read -r f; do
     [ -f "$f" ] || continue
     printf '{"hook_event_name":"PostToolUse","tool_name":"Edit","tool_input":{"file_path":"%s"}}' "$f" \
       | python3 -S -B {{GHM}}/loadout/kits/test/tests/tests.syntax/syntax_check.py
   done
   ```
3. No output means every changed file parses. Each output line that says `no longer parses` names the file, the
   line and column, and the error.
4. Fix each broken file, then run the sweep again.
5. Check the checker itself once: `python3 -S -B {{GHM}}/loadout/kits/test/tests/tests.syntax/syntax_check.py --selftest`.

No model is used. Only the time of one small process per file.

## Report

```
CHECKED:  <n> changed files (<kinds>)
BROKEN:   <file>:<line>:<col> <error>, or none
CHECKER:  selftest ok | failed (<line>)
```

## Rules

- The checker says nothing about a kind it does not know (for example .md). That is not a pass for that file; say so if it matters.
- A file that parses can still be wrong. This checks syntax only; run the tests for behaviour.

## When

Check that every file changed in the repo still parses (Python, JSON, TOML, shell, JavaScript), before a commit or after a batch of edits. Use when many files were edited, after a scripted rewrite, or when a parse error might be hiding in a changed file. Silent for files that parse.
