---
name: informal-paper-claim-extraction
description: Extract claims from an informal mathematical paper with the conventions written inline next to each claim. Use this whenever Max hands over a draft that uses unstated or scattered conventions.
---

# informal-paper-claim-extraction

1. Number each claim in order and copy the sentence verbatim.
2. Beside each, write the definitions and conventions the source itself gives, with line numbers.
3. Where a definition is missing, write MISSING and do not supply one.
4. Save as CLAIMS.json with fields from `pk.py` and run `pk.py bins` for counts.

Parents: smuggled-premise (separate stated from silent premises) x defocus (strip specifics to see the skeleton) x TRIAGE extract claims with source definitions

Status: Method using protocol-kit's commands; not yet tested on this project.
