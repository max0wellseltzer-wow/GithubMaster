---
name: idea-verdicts-vs-folder-count
description: Counts idea rows by verdict and sets the survivors against the architecture's eleven submodules and four plain folders. Use this whenever a backlog decision may contradict ARCHITECTURE.md.
---

# idea-verdicts-vs-folder-count

1. Run `grep -E '^\| [0-9]+ \|' brain/ideas/2026-11-02_idea-decisions.md | awk -F'|' '{print $5}' | sort | uniq -c` for the count of each verdict.
2. Read ARCHITECTURE.md for which projects are submodules and which (tv-lens, tv-forge, tv-desk, tv-exec) are plain folders.
3. List surviving rows that treat a plain folder as a submodule or add a twelfth project, each with its row number as a contradiction. Report only.

Born from: evo. Lens: Socratic elenchus. Parents: split-verdict-rows, idea-verdict-hole.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
