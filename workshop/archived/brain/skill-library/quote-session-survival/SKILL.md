---
name: quote-session-survival
description: Checks whether the sessions behind plans/MAX_QUOTES.json still have a transcript or an archive copy, so that no quote's only source is lost. Use this whenever transcripts are archived or cleaned.
---

# quote-session-survival

1. Run `python -I -c "import json,os,collections as c;q=json.load(open('plans/MAX_QUOTES.json'));n=c.Counter(x['session'] for x in q);A=[os.path.join(p,f) for p,_,fs in os.walk('brain/_archive') for f in fs];[print(s,n[s],sum(s in open(a,errors='ignore').read() for a in A)) for s in sorted(n)]"` from the repo root. It prints each session id, its quote count, and the number of archive files naming it.
2. For each session, also run ls on the Claude projects folder for a transcript matching it.
3. Report sessions with exactly one copy, with the number of quotes riding on them.
4. Those sessions go first into any archive run. Nothing unarchived is deleted.

Born from: birth-by-use. Lens: pilot. Parents: gate-registry, card-truth-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
