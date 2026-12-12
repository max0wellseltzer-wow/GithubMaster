---
name: load-cost-per-note
description: Estimates how many tokens each memory file costs when loaded. Use this whenever the session starts by loading brain files.
---

# load-cost-per-note

1. List the load files with their bytes.
2. Run pk.py loadout.
3. Use bytes as a proxy and say so.
4. Report the largest costs and ones above the flat region.

Parents: stream-quantiles (distribution of a stream) x process-owner-map (attribute cost to owner) x LOADOUT size law

Status: Method using protocol-kit's commands; not yet tested on this project.
