---
name: constants-source-check
description: Check that physical constants used in a script match a cited source. Use this whenever a calculation uses constants typed by hand.
---

# constants-source-check

1. Grep the script for numeric literals.
2. Identify those that are physical constants.
3. Compare against scipy.constants or another named source and print the relative difference.
4. Replace typed literals in the copy and re-run to see if the result changes.

Parents: analytical-chemist (traceable standards) x experimental-physicist (calibration chain) x HONESTY no numbers from memory

Status: Method only: not yet tested on this project.
