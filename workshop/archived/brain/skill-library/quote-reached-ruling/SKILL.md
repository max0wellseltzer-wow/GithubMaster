---
name: quote-reached-ruling
description: Picks a random quote from plans/MAX_QUOTES.json and checks whether it, or its key words, reached DECISIONS.md, since the quotes record carries no link to a ruling. Use this whenever you ask if what Max said was acted on.
---

# quote-reached-ruling

1. Pick one quote at random from the 32 in plans/MAX_QUOTES.json and take its 4 longest words.
2. Check those words in DECISIONS.md and note any matching lines.
3. Run `python -I -c "import json;d=open('DECISIONS.md',encoding='utf-8').read().lower();q=json.load(open('plans/MAX_QUOTES.json',encoding='utf-8'));print(sum(all(w in d for w in sorted(set(x['quote'].lower().split()),key=len)[-4:]) for x in q),'of',len(q))"` to count quotes whose 4 longest words all appear.
4. Report hits and unlinked quotes; no field names a D-number. Never edit MAX_QUOTES.json.

Born from: negative-space. Lens: pilot. Parents: question-not-ruling, mimicry-trust-guard.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
