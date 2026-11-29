---
name: fractal-recall-build
description: Build fractal recall cards for any repo that has a code graph, then print its root card, with no settings changed. Use to try card-based recall on a repo, to see a repo as one small card per scale, or when someone asks for a card index of a codebase.
---

# Fractal recall (build)

Builds one small card per scale of a repo (folder, group, file, symbol) from its code graph, with no model
involved. This skill builds and shows; it does not add a session hook. For the hook, use `fractal-recall-hook`.

## Steps

1. Check the code graph exists: `ls <repo>/graphify-out/graph.json`. If it is missing, stop. The cards are built
   from it, and building the graph is a separate job.
2. Ask the owner before the build. It writes `graphify-out/fractal-cards.db` in the repo. Wait for a yes.
3. Build the cards:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py build <repo>
   ```
   It prints `fractal: <N> cards over <M> files in <S> s -> graphify-out/fractal-cards.db`.
4. Print the root card, the one a session is shown at its start:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py root <repo>
   ```
5. To look one level down, open a child id from the root card:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py open "<id>" <repo>
   ```

## Report

```
BUILT:  <repo>/graphify-out/fractal-cards.db
root:   <root card id> <files> files <symbols> syms
levels: <what you opened, or none>
```

## Rules

- Build only with the owner's yes. The build writes one file inside `graphify-out/`.
- Cards are rebuilt from `graph.json` alone. If the graph is newer than the cards, rebuild.
- Never edit the cards by hand.
