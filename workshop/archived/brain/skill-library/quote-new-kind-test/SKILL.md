---
name: quote-new-kind-test
description: Use this whenever two quotes in plans/MAX_QUOTES.json are crossed and you must say whether the offspring is a new kind or only wording one parent's dictionary already holds.
---

# quote-new-kind-test

1. Run `awk 'NR<=97{for(i=1;i<=NF;i++)a[tolower($i)]=1} NR>97{for(i=1;i<=NF;i++)b[tolower($i)]=1} END{for(w in b)if(!(w in a))n++;print n+0,"words only in the second half"}' plans/MAX_QUOTES.json`.
2. Treat the first and second halves as parent dictionaries. An offspring is a new kind only if its words are in neither list. Otherwise name the parent that can express it.
3. Name the one quote with the most words absent from the other half. That is the case the averages hide.

Born from: operation. Lens: Parable of the lost sheep (Luke 15). Parents: cross-breed, quote-ruling-crosswalk.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
