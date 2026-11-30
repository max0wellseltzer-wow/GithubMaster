---
name: quote-chain-resolve
description: Follows each quote in plans/MAX_QUOTES.json down its chain of session, message id and transcript, and shows where each chain ends. Use this whenever a Max quote is used as the reason for an action.
---

# quote-chain-resolve

1. Run `python -I -c "import json,collections as c;q=json.load(open('plans/MAX_QUOTES.json'));print(len(q),sum(1 for x in q if not x['message']));[print(s,n) for s,n in sorted(c.Counter(x['session'] for x in q).items())]"` from the repo root. It prints the quote count, the empty-message count (one, "Delete the whole thing"), and quotes per session.
2. For each other session id, search the Claude projects transcript folder with grep -rl -F.
3. Mark each chain as complete (quote found), partial (session found, quote not), or ended (no session).
4. Name the link where the most chains stop. Chain length is provenance depth, not five whys.

Born from: mechanism-card. Lens: pilot. Parents: branch-followup-scan, lock-preflight.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
