---
name: claims-bins-report
description: Sort claims into VERIFIED-NOVEL, VERIFIED-KNOWN, FAILED, UNVERIFIABLE-AS-STATED and OPEN-WITH-DECIDER and report all counts. Use this whenever a triage of a document ends.
---

# claims-bins-report

1. Set the bin field for each claim in CLAIMS.json.
2. Run `python ../protocol-kit/scripts/pk.py bins CLAIMS.json`.
3. Copy all five counts into the report, even zeros.
4. Include the missing-pieces list the command prints.

Parents: generator-funnel (counts per stage) x count-min-sketch (counting items) x TRIAGE bins with all counts

Status: Method using protocol-kit's commands; not yet tested on this project.
