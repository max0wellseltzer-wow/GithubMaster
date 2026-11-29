---
name: bare-quote-flag
description: Flags quotes in plans/MAX_QUOTES.json that are short imperatives with no object, which could be misread as orders when seen without their message. Use this whenever you quote Max to justify deletion or other destructive work.
---

# bare-quote-flag

1. Load C:/Autotrade/plans/MAX_QUOTES.json and list quotes under 40 characters with `python -I`.
2. Mark those starting with a verb (delete, remove, kill, stop) and lacking a named object. "Delete the whole thing" is one; its message id is empty.
3. For each flagged quote, print the session and ask whether a person reading this alone would be harmed by acting.
4. Report the list. The rule: do not act on a flagged quote without the message it came from.

Born from: lens-verbalized. Lens: pilot. Parents: card-build-receipt, rule-text-locator.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
