---
name: five-bin-strategy-report
description: Sorts every claim in a strategy report into five bins with all counts shown. Use this whenever a backtest write-up or strategy summary arrives and Max wants to know what in it can be trusted.
---

# five-bin-strategy-report

1. List each claim using only the report's own definitions, never guessing one.
2. Put them in CLAIMS.json with bin set to VERIFIED-NOVEL, VERIFIED-KNOWN, FAILED, UNVERIFIABLE-AS-STATED or OPEN-WITH-DECIDER.
3. Run `python ../protocol-kit/scripts/pk.py bins CLAIMS.json` and report all five counts including zeros.
4. Copy its missing-pieces list into the reply.

Parents: playbook-from-results (claims into ranked plays) x backtest-verdict (verdict per result) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
