---
name: record-drift
kind: check
does: Mark every commit as the outcome, mixed, or work about the work, and draw it.
in: ANCHOR.json
out: SEISMO.json, seismograph.svg
run: works drift_seismograph record
cost: 0
---
The runner does this one: {dir}/SEISMO.json and {dir}/seismograph.svg, with the longest run of work about the work.
