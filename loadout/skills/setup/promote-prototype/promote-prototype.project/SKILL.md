---
name: promote-prototype-project
description: Turns a proven prototype into a coding project folder with layout, tests and stack. Use when a prototype should grow up, or on 'turn this prototype into a project'. Original untouched.
---

# Promote a prototype (project)

A prototype is one file that answers one question. A project is a folder with a layout, starter files, tests,
and the project stack of rules. Promoting copies the prototype's code into a new project. The prototype stays as
it was.

## Steps

1. Read the prototype's file: its purpose, the question, and the answer. Show the owner the answer, so the owner
   confirms it earned promotion.
2. Choose two things with the owner:
   - the new folder (it must not exist, or be empty);
   - the package name: a Python name with no dashes (for example `my_tool`).
3. Ask, in these words: "Promote <prototype file> to a project at <new folder>, package <name>? It creates the
   folder with the project layout and the project stack, and copies the code in. The prototype is not changed.
   Yes or no?" Wait for the answer.
4. Only after a yes, start the project. Add `--no-graph` only if the owner asks for no code graph now:
   ```bash
   python -B {{GHM}}/loadout/starts/project/project.base/new_project.py <new folder> --purpose "<one sentence from the prototype>" --name <package>
   ```
5. Copy the prototype's file into the package, keeping its own name. The starter file stays in place:
   ```bash
   cp <prototype file> <new folder>/src/<package>/<prototype file name>
   ```
6. Run the project's test, so the copied code is seen by the project's checks:
   ```bash
   python -I -B <new folder>/tests/test_<package>.py
   ```
7. Report:
   ```
   PROMOTED: <prototype file> -> project at <new folder> (package <package>)
   prototype: unchanged
   test: PASS | <the failing line>
   nothing committed, nothing pushed
   ```

## Rules

- Never change the prototype file. The promotion is a copy.
- Never commit or push.
- A copy that fails the test is reported, not fixed silently. The owner decides the next change.

## When

Promote a prototype that proved its idea into a coding project, a new folder with the project layout, starter files, tests and the project stack, by starting a project and copying the prototype's code in. Use when a prototype should grow into a project with its own layout, or when someone says "turn this prototype into a project". Creates a new folder; the prototype itself is never changed.
