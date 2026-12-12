---
name: memory-rain-draw
description: Use this whenever a session needs fresh angles from claude_components/memory/MEMORY.md. It draws three entries by date so the draw changes daily, then picks the one that fits the task and amplifies it.
---

# memory-rain-draw

1. Draw with `python -c "import datetime;L=open('claude_components/memory/MEMORY.md',encoding='utf-8').read().splitlines();d=datetime.date.today().toordinal();print(*[L[(d*k)%len(L)][:110] for k in (1,3,5)],sep='\n')"`.
2. Treat the 70 index lines as the varied repertoire made in advance.
3. Pick the drawn entry that best fits the current task and say why.
4. Report the fit and the unused draws, and never edit the memory folder.

Born from: wish. Lens: Clonal selection. Parents: skill-maestro, memory-index-free-riders.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
