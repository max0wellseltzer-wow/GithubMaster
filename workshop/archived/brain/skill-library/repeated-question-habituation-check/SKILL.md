---
name: repeated-question-habituation-check
description: Finds question lines that repeat in the nightly console log and checks each against Max's profile. Use this whenever a run is about to ask Max something, so a question already answered or already asked is not asked twice.
---

# repeated-question-habituation-check

1. Run `grep '?' data/nightly/nightly_console.log | sort | uniq -c | sort -rn | head -5` to list question lines that repeat.
2. For each repeated question, grep its key words in C:\Autotrade\brain\_me\who-max-is.md and record answered or open.
3. Report answered ones as questions to stop asking, with their counts. If the log has no question lines, say that.
4. Never edit either file.

Born from: wish. Lens: Biomimicry. Parents: scheduled-run-forensics, max-inbox.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status EMPTY. Not yet shown to help on a real task.
