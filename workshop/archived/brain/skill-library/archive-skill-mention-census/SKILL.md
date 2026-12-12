---
name: archive-skill-mention-census
description: Counts which skills in skills-archive were ever named in tv-core/progress.txt, treating the 53 entries as a population of survivors, dead and recombined. Use this whenever you wonder what the archive actually earned.
---

# archive-skill-mention-census

1. Run `ls skills-archive | wc -l` and confirm 53 entries, one of them README.md.
2. Run `ls skills-archive | grep -v README | grep -F -f - tv-core/progress.txt | wc -l` to count progress lines naming an archived skill.
3. Call a skill a survivor if a line names it, dead if none does, and recombined if its name joins two parent names, judged by reading. Ask from each skill's side what a session needed that it could have answered.
4. Report counts and the unnamed list only.

Born from: evo. Lens: Good Samaritan (Luke 10). Parents: skill-maestro, clone-family-census.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
