---
name: name-anchor
kind: think
does: Say the outcome in one sentence, and which files are it, before looking at the record.
out: ANCHOR.json
skill: finish-everything
gate: works drift_seismograph anchor
cost: 1
---
Write {dir}/ANCHOR.json before you read any history: {"goal": "<one sentence: what is true for someone outside when this works>",
"object": ["<globs of the files that ARE that outcome>"]}. The process, the tests of the process, notes, research and plans are not it.
In a repo whose product is tools, the tools are the outcome and the notes about them are not. Unsure? Ask the owner: a vague anchor finds nothing.
