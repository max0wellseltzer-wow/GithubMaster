---
name: choose-laws
kind: think
does: Pick the few laws whose break would really hurt.
in: LAWS.json
out: CHOSEN.json
skill: do-not-reopen-lookup
gate: works law_gate choose
cost: 1
---
{dir}/LAWS.json holds what Assay found. Write {dir}/CHOSEN.json: [{"path", "law", "why"}], 12 at most: the records that must never lose a line, the
config that must always parse, the list that must keep its rows. `why` says who would be hurt. Many laws are true and dull: leave them.
`do-not-reopen-lookup` first: a law the owner already ruled on stays out.
