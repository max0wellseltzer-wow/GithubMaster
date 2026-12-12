---
name: fog-of-war
description: Marks which parts of a map are freshly observed versus stale or never seen by last-seen time (dates in item fields, dated lines of a text, file modification times in a folder). Use this whenever Max relies on a status board, notes file or data folder and needs to know which parts are out of date. Pairs with infrared, rot-alarm-latency, heartbeat-ledger and pov-core.
---

# fog-of-war

A TIME lens of the point-of-view family (engine: pov-core). On a strategy-game map, regions nobody has looked at lately go grey, and the map still shows what was there when they were last seen. This lens greys out the stale regions of yours. A folder's regions are its top-level entries, last seen at the newest file modification time inside. A text's regions are its markdown sections or paragraphs, last seen at the latest ISO date written in them. Items are last seen at a date field or an age column. Each region is FRESH (<= fresh days), AGING (<= 4 x fresh), FOG (older) or NEVER SEEN (no date at all), with the fog listed first.

## The tool (ships with this skill)

```
python fog_of_war.py --selftest
python fog_of_war.py <folder|file|text|items.json> [--opt fresh=7 --opt today=2026-10-16] [--json]
```
```python
from fog_of_war import apply
apply("C:/Autotrade/data", fresh=2)["stats"]   # fog, never, aging, fresh  (read-only: only stat() is called)
```
Example: `[fog-of-war] (text) 1 of 2 region(s) in fog (stale 1, never seen 0); fresh 1; stalest 45d`

## Uses and limits

- A modification time shows when a file was written, not whether its content is current. A rewritten old snapshot looks fresh.
- Text dates count only in ISO form (YYYY-MM-DD). Prose dates like "Oct 3" are not read.
- Folder scans stop at 5000 files and read only file metadata, never contents.
