---
name: mission-loadout-table
description: Builds a table of missions and the smallest file set each needs so sessions load by mission. Use this whenever the same few files get loaded for very different jobs.
---

# mission-loadout-table

1. Take five recent mission sentences from brain/CONTEXT.md or the session log.
2. For each, list the files actually read, found by Grep through the session notes.
3. Run pk.py loadout on every set and put the counts and bytes in one table.
4. Mark sets above three law files and offer a smaller row for each.

Parents: skill-maestro (pick skills at a known cost) x context-audit (what is loaded and its cost) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
