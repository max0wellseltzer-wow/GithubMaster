---
name: absent-answer-clauses
description: Use this whenever a rule file tells a session to look something up. It finds lookup rules that never say what to do when nothing is found, the class of the NO_DATA scored as 0 error.
---

# absent-answer-clauses

1. Run `grep -n -i -E 'look for|compare|if |unless|disagrees' brain/_archive/2026-10-31_1233_global-CLAUDE.md | cut -c1-90`.
2. For each hit, read the line and write what happens when the lookup returns nothing.
3. Mark rules with no stated empty case. Report them, never rewrite them.

Born from: erratum. Parents: rules-binding-audit, rule-provenance.

Status: Read and kept by a living Claude (useful 2, fascinating 2): finds lookup rules with no stated empty case, the class behind the NO_DATA scored as 0 erratum. Commands checked, status PASS. Not yet shown to help on a real task.
