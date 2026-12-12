---
name: proof-gate-vs-refusing-certificate
description: Use this whenever a working-rules file and a test file both speak of gates, to find the topic where each is consistent alone but both cannot hold, quote both lines and write the question.
---

# proof-gate-vs-refusing-certificate

1. Run `grep -n -E "Proof gates|would refuse" brain/_archive/2026-10-30_1503_global-CLAUDE.md tv-lens/tests/test_export.py`.
2. Quote both: "Proof gates: suggest them, never require them" and "a certificate would refuse it instead of vouching for it".
3. Show the gap: a refusing certificate is a required gate unless Max can override it.
4. Write the question: is the foundry certificate a suggested gate? List which tests stop failing if it is.

Born from: sheaf-gluing. Parents: null-calibration-certificate, gate-registry.

Status: Read and kept by a living Claude (useful 2, fascinating 2): a rule that gates only suggest and a test where a certificate refuses cannot both hold; the question is written. Commands checked, status PASS. Not yet shown to help on a real task.
