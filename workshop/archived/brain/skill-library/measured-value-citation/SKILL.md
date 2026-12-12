---
name: measured-value-citation
description: Attach a citation and uncertainty to each measured number used in a physics claim. Use this whenever a claim compares a prediction with a measurement.
---

# measured-value-citation

1. List each measured number in the claim.
2. Find the source with year and uncertainty and write them next to the number.
3. If no source can be found, write UNSOURCED and do not use the number.
4. Run `python ../protocol-kit/scripts/pk.py numcheck DRAFT SOURCE...` to find numbers in the draft absent from sources.

Parents: analytical-chemist (traceable calibrated measurements) x data-scientist (provenance of data) x P3 citation on whether the world has measured it

Status: Method using protocol-kit's commands; not yet tested on this project.
