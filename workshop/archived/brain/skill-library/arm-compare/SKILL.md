---
name: arm-compare
description: Compare two exam arms case by case - wins, losses, an exact sign test and which cases differ. Use for any two prompts or for the same prompt run twice, which gives the noise floor.
---

# arm-compare

`python -I -B scripts/armcmp.py RESULTS.jsonl ARM_A ARM_B [SPLIT]`.

Parents: noise-floor-run x Colosseum's pooled 8-1

Status: Tool: its selftest passes; its usefulness here is not yet measured.
