---
name: new-package-ask-check
description: Tests whether a proposed src/ package would be asked about and which names are close. Use before creating a package, on "should this be a new package", or after installing the guard. Read only.
---

# New package ask (check)

A new package is a second system in waiting: a new folder under `src/` can repeat what an existing package
already does. The new-package hook stops the session on the first file of a new package and asks the owner,
naming the packages the repo already has. This check asks that same hook about a proposed name, without writing
anything.

## Steps

1. List the packages the repo has under `src/`:
   ```bash
   ls -d src/*/ 2>/dev/null
   ```
   No `src/` folder: the first package of a repo is never asked about. Say so and stop.
2. Feed the installed hook a fake Write event for one file in the proposed package. Use the repo's own
   copy, so the hook reads this repo:
   ```bash
   printf '%s' '{"tool_name":"Write","tool_input":{"file_path":"<repo>/src/<proposed-name>/__init__.py"}}' \
     | python3 -S -B <repo>/.claude/hooks/rebuild_notice.py
   ```
   Output with `"permissionDecision": "ask"`: the package would be asked about. Its reason lists the packages
   and the closest by name. No output: the package exists already, or the hook is not installed (check that
   `.claude/hooks/rebuild_notice.py` exists).
3. Decide with the owner, not for him: does an existing package do the job? If yes, extend it. If no, the new
   package is his call.
4. Report in this shape:
   ```
   NEW PACKAGE CHECK: src/<proposed-name>/
   would ask: yes | no (exists) | not installed
   existing:  <package>, <package>, ...
   closest:   <package> (shared words: <words>) | none
   verdict:   extend <package> | new package, owner decides
   ```

## Rules

- This check writes nothing and runs nothing except the hook's own answer.
- A hook error (a traceback) is a finding: report it as "the hook failed", with its last line. Do not treat it as a pass.
- Installing the hook changes the repo's settings: use `new-package-ask-install`, and ask first.

## When

Test whether a proposed new package folder under src/ would be stopped and asked about, and which existing packages it is closest to by name. Use before creating a new top-level package or folder, when someone asks "should this be a new package", or after installing the new-package guard. Reads only; creates nothing.
