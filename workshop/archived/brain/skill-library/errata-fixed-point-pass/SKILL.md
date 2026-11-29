---
name: errata-fixed-point-pass
description: Restates tv-screener/errata.md entries in repeated passes and reports which stay unchanged, plus one change to how errata are written. Use this whenever errata phrasing is suspected of hiding thin concepts.
---

# errata-fixed-point-pass

1. Run `grep -o -E '\[[A-Z]+\]' tv-screener/errata.md | sort | uniq -c | sort -rn` to count tag types.
2. Pass 1 restates each entry of one tag in a single sentence. Pass 2 restates those sentences again, in your reply only.
3. An entry whose sentence does not change is a fixed point. The rest is phrasing.
4. Propose one change to the way entries are made. Do not edit the file.

Born from: outside. Lens: Promptbreeder. Parents: quit-test-restatement-count, screens-versus-errata-ratio.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
