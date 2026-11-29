---
name: colosseum-unscored-fence
description: Use this whenever a colosseum result shows fewer items scored than run, such as item 46, and you want the reason for the gap read before anyone patches it.
---

# colosseum-unscored-fence

1. Run `awk -F'|' '/^\|/ && $3+0!=$4+0' brain/ideas/2026-10-31_prompt-colosseum/results.md` to print rows where two counts differ.
2. Search the file for 46 and record 4 of 5 scored, with the crash on the fifth, as a gap and not a pass.
3. Before scoring recovery from free notes, ask why the crash path exists and what it guarded.
4. Report only.

Born from: empty-job. Lens: Chesterton's fence. Parents: lysogen-guard, read-as-human.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
