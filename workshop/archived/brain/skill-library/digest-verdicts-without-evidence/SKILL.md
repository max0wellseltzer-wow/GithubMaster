---
name: digest-verdicts-without-evidence
description: Use this whenever a lean-study digest verdict is about to justify a new startup rule. It counts USE verdicts whose EVIDENCE line says none, so those stay proposals.
---

# digest-verdicts-without-evidence

1. Run `awk '/^EVIDENCE: none/{e=1} /^USE:/{u=$2; sub(/[;.,]$/,"",u); t[u]++; if(e)n[u]++; e=0} END{for(k in t)print k, t[k], n[k]+0}' brain/library/lean-study/digests/d16.md` to print each verdict, its total and its no-evidence count.
2. For each verdict resting on EVIDENCE none, note the item id; it is a judgment, not a measured finding.
3. Report only. Any rule change that leans on those verdicts is written as a proposal marked unsupported.

Born from: register. Parents: lean-study-reread, blocker-provenance.

Status: Read and kept by a living Claude (useful 2, fascinating 1): tallies USE verdicts resting on EVIDENCE none per digest; a real gate before a startup rule, reusable on any digest. Commands checked, status PASS. Not yet shown to help on a real task.
