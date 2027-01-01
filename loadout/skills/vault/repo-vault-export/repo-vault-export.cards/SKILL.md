---
name: repo-vault-export-cards
description: Exports the repo's cards as linked Obsidian notes. Use when the user wants to browse the repo in Obsidian, or says "export the cards" or "make the vault". Writes after a yes.
---

# Repo vault export (cards)

The repo's cards are a map of folders and groups. Obsidian can draw that map as linked notes. This writes those notes
into a vault folder, and leaves everything else in the folder alone.

## Steps

1. Ask for the vault folder: an Obsidian vault on the user's machine or in the repo. Propose `<repo>/obsidian-vault`.
2. Make sure the card index is current: `python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py build <repo>`.
   If it prints an error about a missing graph, stop and say the graph must be built first.
3. Plan the export and show what it removes and writes: the notes it made before are replaced; no other file is touched.
   Ask: "Export the cards to <vault folder> at depth 3?" Wait for a yes. Pick another depth only if the user asks.
4. After the yes, run:
   `python3 -B {{GHM}}/loadout/kits/find/fractal/fractal.obsidian/fractal_vault.py export <repo> <vault folder> --depth 3`
5. Report the count of notes written, and the path of the vault folder. Remind the user: the `say:` line in a note is
   theirs, and it is kept on the next export.

## Rules

- Write only into the vault folder named by the user. Never into the repo's own cards database by hand.
- A depth above 3 gives many notes. Say how many before running it.
- The `.obsidian` folder is the user's. Never edit it.

## When

Export the repo's card index into an Obsidian vault folder as linked notes, one per folder and group card, so the repo can be walked as a graph in Obsidian. Use when the user wants to browse the repo in Obsidian, or asks to "export the cards" or "make the vault". Asks for the vault folder and writes only there, after a yes.
