---
name: quote-ruling-crosswalk
description: Map each quote to the DECISIONS.md rows that cite it or are based on it, and list quotes that back no ruling. Use this whenever you need Max's exact words for a rule.
---

# quote-ruling-crosswalk

1. List the rulings that quote Max with `grep "verbatim" DECISIONS.md | cut -d'|' -f2`. It prints the D-number of each row that carries his words.
2. Take the rarest words in each quote of plans/MAX_QUOTES.json, then run grep -n in DECISIONS.md for those words and for the quote's date.
3. List quote to D-number pairs, and the unpaired quotes.
4. Pairing by words is a guess; mark the weak ones.

Born from: round-one. Lens: pilot. Parents: question-not-ruling, smuggled-premise.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
