---
name: promote-prototype-seed
description: Turns a proven prototype into a seed folder with rules, tests and a guard. Use when a throwaway answered its question and must be kept, or on 'make this prototype a real repo'. Original untouched.
---

# Promote a prototype (seed)

A prototype is one file, with no rules, that answers one question. A seed is a small repo that needs nothing
afterwards. Promoting copies the code into a new seed. The prototype is never upgraded in place: it stays the
record of the question and its answer.

## Steps

1. Read the prototype's file. Its docstring holds the purpose, the question and the answer. Show the owner the
   purpose line and the answer, so the owner confirms it earned promotion.
2. Choose two things with the owner:
   - the new folder (it must not exist, or be empty);
   - the package name: a Python name with no dashes (for example `my_tool`), since the prototype's name may have one.
3. Ask, in these words: "Promote <prototype file> to a seed at <new folder>, package <name>? It creates the folder,
   runs git init, and copies the code in. The prototype is not changed. Yes or no?" Wait for the answer.
4. Only after a yes, seed the new folder:
   ```bash
   python -B {{GHM}}/loadout/starts/seed/seed.base/seed.py <new folder> --purpose "<one sentence from the prototype>" --name <package>
   ```
5. Copy the prototype's file into the package, keeping its own name. The seed's placeholder file stays:
   ```bash
   cp <prototype file> <new folder>/src/<package>/<prototype file name>
   ```
   Use the copy command for the owner's system if `cp` is not there (a copy of one file is enough).
6. Run the seed's test, so the copied code is seen by the rules:
   ```bash
   python -I -B <new folder>/tests/test_<package>.py
   ```
7. Report:
   ```
   PROMOTED: <prototype file> -> seed at <new folder> (package <package>)
   prototype: unchanged
   test: PASS | <the failing line>
   nothing committed, nothing pushed
   ```

## Rules

- Never change the prototype file. The promotion is a copy.
- Never commit or push. The seed says so, and so does this skill.
- A copy that fails the test is reported, not fixed silently. The owner decides the next change.

## When

Promote a prototype that proved its idea into a seed, a new folder with rules, tests and a guard, by seeding a fresh folder and copying the prototype's code in. Use when a throwaway prototype answered its question and must now be kept, or when someone says "make this prototype a real repo" and it needs no upkeep. Creates a new folder; the prototype itself is never changed.
