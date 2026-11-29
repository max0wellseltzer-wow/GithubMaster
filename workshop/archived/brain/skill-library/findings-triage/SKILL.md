---
name: findings-triage
description: Reads the candidate findings in brain/structures/FINDINGS.md and records a human or living-Claude verdict per row (FINDING, NOISE, NOT-HERE) in brain/structures/findings_verdicts.jsonl, append-only, so the digest learns which skills' promises come true. Use this whenever FINDINGS.md was regenerated and nobody has read it.
---

# findings-triage

1. Read the first 20 unjudged rows: `python -I -c "import json,re,pathlib;d=set(json.loads(l)['skill'] for l in pathlib.Path('brain/structures/findings_verdicts.jsonl').read_text().splitlines()) if pathlib.Path('brain/structures/findings_verdicts.jsonl').exists() else set();rows=[l for l in pathlib.Path('brain/structures/FINDINGS.md').read_text(encoding='utf8').splitlines() if l.startswith('| \`')];print(*[r for r in rows if r.split('\`')[1] not in d][:20],sep='\n')"`.
2. For each row, read the skill's promise and what came back, and decide: FINDING (a session would act on it), NOISE (prints something, means nothing), NOT-HERE (needs the PC).
3. Append one line per row to `brain/structures/findings_verdicts.jsonl`: `{"skill": "<name>", "verdict": "FINDING|NOISE|NOT-HERE", "why": "<short>", "judge": "<session id or Max>", "at": "<date>"}`. Never rewrite earlier lines.
4. When 20 verdicts exist, say the FINDING rate. Under 3 of 20 is FINDINGS.md's own kill line, and findings.py should then keep only living-judged skills.

Born from: structures. Parents: findings.py, living_judge.py (verdict rows, Max's living-judge ruling).

Status: writes a row another structure reads (the first skill of the write form over brain/structures). Not yet judged.
