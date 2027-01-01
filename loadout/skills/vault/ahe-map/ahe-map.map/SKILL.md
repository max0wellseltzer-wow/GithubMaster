---
name: ahe-map-map
description: Maps an outside repo or paper idea by idea as built, here or open. Use on "what does this project have that we lack" or a new method. Shows the map and asks before saving.
---

# AHE map (map)

Outside methods look like one big idea until each part is set against what you already have. This writes one row per
idea, with a status that the repo can prove, so nothing is claimed twice and nothing is copied blind.

## Steps

1. Ask for the source: its file, folder or link, and the name of the method. Read its ideas, one at a time.
2. For each idea, write one row: the idea in five words, where it sits in the source (section or file), and the repo's
   own name for the same thing.
3. Find the repo's version. Search by the idea's words: `grep -rln "<word>" loadout/ .claude/ | head -10`.
4. Set the status, and only one:
   - `built`: a piece in the repo does it now. Name its path.
   - `here`: the repo had it before, under another name. Name the path.
   - `open`: not built. It would change an existing piece, or it needs the owner's yes. Say which.
5. Write the table:
   ```
   | idea | where in source | repo's own idea | status | path |
   |---|---|---|---|---|
   ```
6. Show the table and ask: "Save this map to <path>?" Save only after a yes.
7. Check its names: `python3 -B {{GHM}}/loadout/skills/vault/research-to-piece/piece_table.py check <map.md>`.

## Rules

- `built` and `here` need a path that exists. A status with no path is `open`.
- Do not build an `open` idea here. It waits for the owner.
- One row per idea. Keep the source's own words for the idea, so it can be found again.

## When

Map an outside harness, paper or repo idea by idea against this repo - for each idea, where it sits in the source, what this repo already has under another name, and whether it is built, here already, or open. Use when someone asks "what does this project have that we lack", or when a new outside method needs a status per idea. Shows the map first and asks before saving.
