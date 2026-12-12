---
name: wave-yield
description: Use this whenever Max asks "what survived the wave?" after a merge pass, cull or burst of new skills - compares two skill-library snapshots (folder roots) and reports births, deaths split into merged ("X merged into Y", from "(merged from X)" text or X's files now living in Y) and killed, overall yield, and per-family yield from a family map or skills-index FAMILIES. Pairs with skill-finder, library-vitals, lineage-ledger and skills-index.
---

# wave-yield

A wave of library edits (a merge pass, a cull, a generative burst) changes many folders at once, and "how many survived and where did the rest go?" is easy to answer wrongly by eye. This compares a before snapshot (usually an archive under `~/.claude/skills_archive/`) with the library after it, and accounts for every skill.

## The tool (ships with this skill)

`wave_yield.py` - pure stdlib (imports skills-index only for `--families index`), selftest 8/8:

```
python wave_yield.py BEFORE_ROOT                         # vs ~/.claude/skills
python wave_yield.py BEFORE_ROOT AFTER_ROOT --families index
python wave_yield.py --selftest
```

From Python: `wave_yield(before, after, families=None | dict | "index")` returns births, deaths, survivors, `merges` {dead: host}, `merge_evidence` ("text" or "files"), killed, yield and per-family counts. `snapshot()`, `merge_targets()` and `load_families()` are reused by skill-finder and library-vitals.

## Uses and limits

- A death is "merged" when a surviving SKILL.md says "merged from X" (also "merged from X and Y"), else when any non-SKILL.md file of X has an identical content hash in a surviving folder. A rewritten tool leaves no hash trace, so an unlabelled merge of rewritten code shows as killed: check killed entries by hand.
- A skill counts only if its folder holds a SKILL.md; `synced/` is ignored. Renames show as a birth plus a death.
- With a family map, an absorbed skill that the map no longer lists inherits its host's family, so merges count in the family they came from. Skills in no family go to "Other".
