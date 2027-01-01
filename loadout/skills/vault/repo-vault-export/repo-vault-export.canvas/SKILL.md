---
name: repo-vault-export-canvas
description: Draws the repo architecture as an Obsidian canvas. Use when the user wants "a picture of the repo in Obsidian" or an "architecture canvas". Needs the code graph, asks first.
---

# Repo vault export (canvas)

A picture of which file uses which is faster to read than a folder list. This draws the architecture canvas from the code
graph, and gives it to the user's vault only after they say yes.

## Steps

1. Check the code graph exists: the file `graphify-out/graph.json` in the repo. If it does not, stop and say so. The canvas
   cannot be drawn without it.
2. Draw the canvas. The drawing script writes `architecture.canvas` into the repo root and prints nothing:
   `python3 -B {{GHM}}/loadout/kits/remember/obsidian/obsidian.base+canvas/canvas_map.py <repo>`
3. Check it was written: `ls -l <repo>/architecture.canvas`. Its time must be now. If it is missing or old, the drawing
   failed silently: say so and do not go on.
4. Ask: "Copy architecture.canvas into <vault folder>?" Propose the vault folder the user chose before. Copy only after a yes.
5. Report: the box count (the number of `"type":"text"` nodes) and the path of the copy.

## Rules

- The canvas is a picture of the most-used files, not every file. Say that when you report.
- Never write into the user's vault without the yes.
- Do not edit the canvas by hand.

## When

Draw the repo's architecture as an Obsidian canvas - one box per code file with what its docstring says it is, grouped by folder, with arrows for which file uses which - and copy it into a vault after a yes. Use when the user wants a picture of the repo in Obsidian, or asks for an architecture canvas. Needs the code graph built first.
