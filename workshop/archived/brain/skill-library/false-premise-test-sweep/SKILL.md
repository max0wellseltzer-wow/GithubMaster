---
name: false-premise-test-sweep
description: Use this whenever tv-screener/tests.json needs a hard look. It states a deliberately false claim that most of its 7821 lines repeat each other, then measures which part of the claim survives.
---

# false-premise-test-sweep

1. State the false premise in chat first, namely that most tests here repeat another test.
2. Run python -I with a short script, passing tv-screener/tests.json as an argument, to print the top-level keys and the entry count under each.
3. Hash every entry with its id and name removed, then count identical groups and near groups that differ in one field.
4. Report the groups and the most varied field. Say which part of the premise was true and leave the file as is.

Born from: birth-by-use. Lens: De Bono provocation. Parents: shapley-tests, cost-myth-test.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Not yet run on real work.
