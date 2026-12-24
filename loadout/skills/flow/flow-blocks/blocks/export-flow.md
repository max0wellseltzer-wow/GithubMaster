---
name: export-flow
kind: do
does: Write a flow as a fab0 pipeline.
out: PIPELINE.yml
run: works fab0_bridge export
cost: 0
---
The runner does this one: {dir}/PIPELINE.yml, one state per block, and each gate's own words asked for in its outputs.
