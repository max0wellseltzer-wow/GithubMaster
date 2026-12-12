---
name: referee-packet-memory
description: Packs a memory audit for a hostile referee with no prose or answer key. Use this whenever a brain audit goes to another AI for review.
---

# referee-packet-memory

1. List the claims in a plain claims file.
2. Run pk.py refpack OUTDIR CLAIMS.txt FILE... with the scripts and data.
3. Check the packet holds no authoring prose.
4. Ask for PASS, FAIL or UNDECIDABLE-FROM-FILES for each.

Parents: receipt-vault (seal inputs and rerun command) x hostile-caller-pass (attack list) x REFEREE no answer key

Status: Method using protocol-kit's commands; not yet tested on this project.
