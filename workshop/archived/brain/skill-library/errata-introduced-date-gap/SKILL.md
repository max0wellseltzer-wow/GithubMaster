---
name: errata-introduced-date-gap
description: Use this whenever a tv-screener erratum is added, to report which entries never state when the fault entered, so detection lag stays unknown.
---

# errata-introduced-date-gap

1. Run Select-String on tv-screener/errata.md for ISO dates and count entries versus dates per entry.
2. List entries that name a fix date but no introduction date.
3. For entries citing a plant file, record the "N of N killed" ratio, and list entries with no plant.
4. Each day, print only the newest three entries with these gaps to the console, changing nothing.

Born from: negative-space. Lens: Yoga darshana. Parents: crispr-errata-immunity, errata-link-pass.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
