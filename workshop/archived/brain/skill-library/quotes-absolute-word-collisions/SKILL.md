---
name: quotes-absolute-word-collisions
description: Use this whenever you need to apply a Max quote and must first check whether another quote in plans/MAX_QUOTES.json collides with it, since 195 short lines hold many absolute statements.
---

# quotes-absolute-word-collisions

1. Run `grep -c -i -E 'never|always|only|must' plans/MAX_QUOTES.json` to count lines using absolute words.
2. Run `awk '{s+=length($0)} END{print NR" lines, "int(s/NR)" bytes average"}' plans/MAX_QUOTES.json`. The small average shows the quotes are terse and context-free.
3. For the quote you plan to use, list any other absolute quote on the same topic and name the force that separates them.
4. Report the pair and the arrangement that resolves it. Do not edit the file.

Born from: birth-by-use. Lens: Alexander's pattern language. Parents: quote-reached-ruling, rule-text-locator.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
