---
name: readme-scale-shrink
description: Use this whenever mindpack/README.md is about to seed a new skill, to show what each shorter copy of it still carries.
---

# readme-scale-shrink

1. Count structure with `awk '/^#/{h++} /^[-*] /{b++} /^$/{e++} END{print "headings",h+0,"bullets",b+0,"blank",e+0,"lines",NR}' mindpack/README.md`.
2. Make three copies in the scratchpad: full 3860 bytes, headings only, first line only. Note each size.
3. List bullets whose subject appears in no heading. They vanish first.
4. Report survivors and losses without editing the README.

Born from: register. Lens: Marcus Aurelius, view from above. Parents: skill-maestro, mindpack-promotion-bill.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
