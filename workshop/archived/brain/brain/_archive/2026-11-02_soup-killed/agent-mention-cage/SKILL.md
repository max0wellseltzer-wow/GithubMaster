---
name: agent-mention-cage
description: Counts how often each file in .claude/agents is named in tv-core/progress.txt, with the usual agent roster summary banned. Use this whenever an agent's place in the build record is in doubt.
---

# agent-mention-cage

1. Do not write a roster that describes each agent file. That summary is banned.
2. From the repo root, run `python -c "import glob,os;t=open('tv-core/progress.txt',encoding='utf-8').read();[print(n,t.count(n)) for n in (os.path.basename(f)[:-3] for f in sorted(glob.glob('.claude/agents/*.md')))]"`. It prints each agent name, such as edge-adversary or lean-reader, with its mention count in progress.txt.
3. For each agent with zero mentions, restate its job three ways, with different verbs and different readers.
4. Report whether the restatements agree. A split means the file's wording is a rut.

Born from: cagewright. Lens: Shannon's restatement. Parents: unshelved-rows-count, session-roster.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
