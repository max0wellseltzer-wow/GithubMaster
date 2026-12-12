---
name: glossary-shift-strips
description: Builds a glossary from frequent fetch log terms and swaps each term in one sample line for the seventh later one, then repairs the line. Use this whenever the fetch log is read for assumptions about what its lines mean.
---

# glossary-shift-strips

1. Run `awk '{for(i=1;i<=NF;i++) c[$i]++} END{for(w in c) if (c[w]>=50) print w}' brain/library/fetch.log | sort | head -40` to build the glossary.
2. Take one sample line from `sed -n "$(( $(wc -l < brain/library/fetch.log) % 100 + 1 ))p" brain/library/fetch.log` and obey it as the only line to rewrite.
3. Replace each glossary term with the term seven places later, then repair the line until it reads as a true log event.
4. Report swaps that could not be repaired. Strips alone are only recombination. Do not write to the log.

Born from: outside. Lens: Oblique Strategies. Parents: plain-terms, progress-year-later-glossary.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
