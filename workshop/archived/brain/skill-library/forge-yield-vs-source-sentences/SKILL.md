---
name: forge-yield-vs-source-sentences
description: Use this whenever forge.py's made skills must be traced back to the sentences of LEARNING_LIMITS_2026-10-22.md, to see which source sentences yielded no skill and which made skills cite no source.
---

# forge-yield-vs-source-sentences

1. Number each table row and bullet of `skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md` as one source sentence.
2. Run `python -c "import json,os;m=json.load(open('brain/ideas/2026-11-01_protocol-skills/made.json'));p=[n for n in m if os.path.exists('skill-library/%s/SKILL.md'%n)];q=[n for n in p if 'LEARNING_LIMITS' in open('skill-library/%s/SKILL.md'%n,encoding='utf8',errors='replace').read()];print(len(m),len(p),len(q))"` to print skills made, skills on disk, and skills citing this file.
3. Grep each sentence's key number in the made SKILL.md files and list sentences with no hit.
4. Report made skills with no source sentence as unsourced.

Born from: protocol-skill-forge. Parents: forget-the-name, learning-limits-offset-check.

Status: Read and kept by a living Claude (useful 2, fascinating 1): maps forge-made skills back to the source sentences and counts sentences that yielded none and skills citing no source. Commands checked, status PASS. Not yet shown to help on a real task.
