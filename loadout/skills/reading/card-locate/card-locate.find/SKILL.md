---
name: card-locate-find
description: Finds where something lives in one call via recall cards, not grep. Use when asked 'where is this function, file or topic', a grep would return many hits, or the repo has cards built.
---

# Card locate (find)

A repo with fractal cards answers "where is it" with a few short cards. This skill asks for the best cards
at every scale in one call. For one step at a time, use `card-locate-walk`.

## Steps

1. Check that the card database exists in the repo:
   ```bash
   ls graphify-out/fractal-cards.db
   ```
   If it is missing, stop. Building it writes a file in the repo, so ask the owner first. Then build it with
   `python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py build <repo>` (it needs
   `graphify-out/graph.json`; say so if that is missing too).
2. Ask for the cards that match the words of the question (3 to 6 words, plain names):
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py find "<word1> <word2> <word3>" <repo> --budget 3000
   ```
   `--budget` is in bytes; the default is 1500. Lower it for a shorter answer, raise it for more cards.
3. Read each card. The lines mean:
   - `@` the card id, its kind, its file and symbol counts
   - `=` what is inside, from names only
   - `>` a child card to open next
   - `~` another card this one is tied to (who imports or calls it)
4. Open one card for its children or its symbols:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py open "<id>" <repo>
   ```
5. Read a file only after its card has named it. Read the line range the symbol sits in, not the whole file.
6. If no card fits the words, try two other words once. Then fall back to a grep and say so.

## Report

```
FOUND:  <id> <kind> <path or symbol>
match:  <the = line that fits>
ties:   <~ cards, or none>
next:   <file and line range to read>
```

## Rules

- Read the cards first. A grep is the fallback, not the first step.
- Never claim a location that no card or line showed.
- Cards are built from the code graph, not by a model. A gist can be stale: check the file.

## When

Find where something lives in a repo in one call, by its fractal recall cards (folders, groups, files, symbols at every scale), instead of a grep through every file. Use when asked where a function, file or topic is, when a grep would return many hits, or when the repo has cards built.
