---
name: errata-log
description: Logs each error you made and fixed, with the test that would have caught it. Use after fixing a wrong number, check, file or claim, or asked to 'keep an errata log'.
---

# Errata log

A fixed error is only half the lesson. The log keeps the error, the fix, the test that catches it, and the kind
of mistake. Three entries of one class mean a check for that class is owed.

## Steps

1. When an error in your own work is found and fixed, open `ERRATA.md` at the repo root. Create it with the
   heading `# Errata` if it is missing.
2. Append one entry at the end. Never edit or delete an old entry:
   ```
   ## YYYY-MM-DD: <short title>
   error:  <what was wrong, quoted>
   fix:    <what changed, and the commit if there is one>
   catch:  <command that fails on the old version>
   class:  <wrong number | wrong sign | off by one | look-ahead | stale data | wrong file | other: say which>
   ```
3. Check the catch: run the command against the old version in a throwaway copy and confirm it fails there. If it
   passes on the old version, it is not a catch: find a test that does fail, or write one.
4. Look at the classes: if one class has three entries, name the check owed for it (a falsifier, a plant, a test).
5. Report the entry and the owed check, if any.

## Report

```
ENTRY:  <title> (<class>)
CATCH:  <command> fails on old version: yes | NO (<what was done>)
OWED:   <check for a class with three entries, or none>
```

## Rules

- Append only. The log is history.
- Quote the error. A paraphrase hides what was wrong.

## When

Record each error you made and fixed, in a plain log with the test that would have caught it and its class, so repeated kinds of mistake show up. Use after fixing a wrong number, a broken check, a wrong file or a wrong claim, or when asked to keep an errata log. Writes one entry per error.
