---
name: self-study-claims-audit
description: Extract the claims made in the protocol self-study and grade each by evidence. Use this whenever PROTOCOL_SELF_STUDY.md is cited as support.
---

# self-study-claims-audit

1. Read C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress\PROTOCOL_SELF_STUDY.md read-only.
2. Extract each claim with its evidence into CLAIMS.json.
3. Run `pk.py grade CLAIMS.json`.
4. Report claims that rest only on the self-study's own scoring.

Parents: cognitive-scientist (self-report validity) x computational-social-scientist (measuring mechanisms) x TRIAGE extract claims

Status: Method using protocol-kit's commands; not yet tested on this project.
