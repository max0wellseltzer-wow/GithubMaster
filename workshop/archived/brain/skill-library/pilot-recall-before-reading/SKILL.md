---
name: pilot-recall-before-reading
description: Quizzes from memory which skill names passed in each pilot sample before opening RESULT.md, then diffs recall against the file. Use this whenever a pilot result is cited from memory or two sample lists must be compared.
---

# pilot-recall-before-reading

1. Before reading, write the predicted pass names and counts for sample A and sample B.
2. Run `grep -i 'passes:' brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md | awk -F'passes: ' '{n=split($2,a,", "); print substr($1,1,20), n" names"}'`.
3. List names you missed, invented, or found in one sample only. Those misses go in the report.
4. The mechanism works here as a recall probe on named lists. The spacing part is only an analogy.

Born from: mechanism. Lens: Sutta oral transmission. Parents: skill-maestro, live-specimen-from-pilot-passes.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
