---
name: card-locate-walk
description: Find a file or symbol in a repo by opening its fractal recall cards one level at a time, from the root card down, until a file card names it. Use when a question is about one part of a big repo and you want the smallest read at each step, or when the one-call find gave too many cards.
---

# Card locate (walk)

Descend the card tree one card per step. Each step costs one short card; a grep costs every file it hits.
For the one-call version, use `card-locate-find`.

## Steps

1. Check the card database exists: `ls graphify-out/fractal-cards.db` in the repo. If it is missing, stop and ask
   the owner before building it (it writes a file in the repo).
2. Read the root card. It is the first card a session is shown:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py root <repo>
   ```
3. Pick the one `>` child whose gist fits the question. A `>` line is `> <id> <TAB> <weight> <TAB> <gist>`:
   the id is the text between `> ` and the first tab. Open it:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py open "<child id>" <repo>
   ```
4. Repeat step 3 on the card you opened. A `>` line can be a group, an id like `<folder>/#<first>..<last>`
   (named after its first and last child): open it the same way. The `@` line of each card says its kind.
5. Stop at a file card or a symbol card. A file card's `>` children are its symbols, ids like
   `<path>#<name>()@L<line>`. A symbol card has a `src <path>:<line>  (Read with offset=..., limit=60)` line:
   read only that range.
6. If six steps pass with no file card, stop and run `card-locate-find` with the question's words. Say that you
   switched.

## Report

```
PATH:   <root id> > <id> > ... > <file or symbol id>
found:  <path>:<line range>
ties:   <~ cards seen on the way, or none>
steps:  <number of cards opened>
```

## Rules

- Open one card per step. Never open two siblings "to compare" unless the first gave no fit.
- A `~` tie is a lead for a second look. It is not an answer.
- Cards are built from the code graph and can be stale. Check the file before you quote it.
