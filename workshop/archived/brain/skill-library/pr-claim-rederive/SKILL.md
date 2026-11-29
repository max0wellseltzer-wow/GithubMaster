---
name: pr-claim-rederive
description: Re-derive each claim in a pull request description from the scripts and not from its wording. Use this whenever a PR description reports numbers.
---

# pr-claim-rederive

1. Extract every sentence with a number or test result from the description.
2. Rerun the command that should produce each.
3. Compare printed values with the description.
4. Mark PASS, FAIL or UNDECIDABLE-FROM-FILES, and say why for the last.

Parents: peer-verify (re-derive numbers) x health-informatician (provenance of each number) x REFEREE

Status: Method only: not yet tested on this project.
