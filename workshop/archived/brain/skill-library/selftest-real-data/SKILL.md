---
name: selftest-real-data
description: Requires a tool in the memory system to run on real data and not only its selftest. Use this whenever a new brain script has only passed its own test.
---

# selftest-real-data

1. Run the selftest and record it.
2. Run the script on real brain files.
3. Compare outputs, looking for dates and encodings that differ.
4. Report differences.

Parents: plant-ledger (planted bugs in a temp copy) x windows-port-audit (failures the CI cannot see) x session finding real data caught a gap

Status: Method only: not yet tested on this project.
