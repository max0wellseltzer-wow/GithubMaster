---
name: script-undeclared-assumptions
description: List the assumptions a script makes that its documentation does not state. Use this whenever a script is trusted for results and its docstring is short.
---

# script-undeclared-assumptions

1. Read the script's first lines and note what is declared.
2. Grep for hardcoded paths, magic constants, timezone use and sort order.
3. Run it on an altered input to see which assumption bites.
4. Write each undeclared assumption with the line number and the effect.

Parents: probe-kit (edge input table) x adversary-eye (first unverified input) x REFEREE

Status: Method only: not yet tested on this project.
