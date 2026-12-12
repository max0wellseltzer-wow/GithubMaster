---
name: progress-retire-candidates
description: Use this whenever tv-core/progress.txt has grown and you need to know which open items keep getting re-listed, split into ones within our power and ones that are not, using a retire-after-3-mentions count.
---

# progress-retire-candidates

1. Run Select-String on tv-core/progress.txt for "^Session" and "^D\d+" to list session headers and decision ids.
2. Pick lines that say next, todo, pending or waiting, then count how many sessions repeat each one with Select-String -SimpleMatch on a key phrase.
3. Label each item as in our power (a code or test change here) or not (Max's call, outside service, missing data).
4. Items repeated 3 or more times without a closing line become retire candidates. Print the table in chat only and leave the file unedited.

Born from: register. Lens: Stoic dichotomy of control. Parents: keep-or-cut, settled-mention-since.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
