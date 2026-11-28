---
name: quote-source-resolves
description: Check whether each session and message id in the quote file can still be found in a transcript or commit on this PC. Use this whenever a quoted Max sentence is leaned on as a ruling.
---

# quote-source-resolves

1. List the session and message id lines with `grep -n -i -E "session|message" plans/MAX_QUOTES.json | head -40`, without editing the file.
2. Run transcript-grep on each id and on the quote's rarest words.
3. Label each quote FOUND-EXACT, FOUND-PARAPHRASE or NOT-ON-THIS-PC.
4. Leave plans/MAX_QUOTES.json untouched, because it holds Max's words.

Born from: round-one. Lens: pilot. Parents: mimicry-trust-guard, session-undertaker.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
