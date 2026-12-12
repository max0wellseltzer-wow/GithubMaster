---
name: most-reread-paths
description: Ranks the Read-tool summaries repeated most in tv-guard/data/session.chain.jsonl and separates files we could shrink from ones we cannot. Use this whenever you want to cut repeated reads.
---

# most-reread-paths

1. Print the top 20 Read summaries by count with `python -I -c "import json,collections as c;n=c.Counter((b['summary_sha256'],str(b.get('summary'))[:200]) for b in (json.loads(l)['body'] for l in open('tv-guard/data/session.chain.jsonl',encoding='utf-8')) if b.get('tool')=='Read' and b.get('summary_sha256','')[:8] not in ('','e3b0c442'));[print(v,k[1]) for k,v in n.most_common(20)]"`.
2. Check each summary is a path before saying so.
3. Split into files in our control and fixed ones.
4. Report only.

Born from: max-wish. Lens: pilot. Parents: skill-maestro, mailbox-read.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
