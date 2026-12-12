---
name: novelty-search-ledger
description: Run the novelty gate on a result with the standard name, exact queries and a KNOWN, REDERIVED or NEW-TO-SEARCH verdict. Use this whenever the word new is about to be written.
---

# novelty-search-ledger

1. Confirm the VERIFY gate has been passed; if not, stop.
2. Run `python ../protocol-kit/scripts/pk.py queries "STANDARD NAME" "statement"` and list queries used.
3. Search the Max corpus with Grep first, then the outside literature.
4. Write KNOWN, KNOWN-REDERIVED or NEW-TO-SEARCH beside the exact queries and the date.

Parents: research-software-engineer (reproducible provenance of queries) x trap-street (plant a known fake to test detectors) x NOVELTY search before new

Status: Method using protocol-kit's commands; not yet tested on this project.
