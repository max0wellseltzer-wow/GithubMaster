---
name: quotes-redo-count
description: Use this whenever a quote file is treated as a record, to count entries that repeat or extend an earlier entry from the same message and print an order without the repeat.
---

# quotes-redo-count

1. Run `python3 -c "import json;d=json.load(open('plans/MAX_QUOTES.json'));w=[a['quote'] for a in d for b in d if a is not b and a['message'] and a['message']==b['message'] and len(b['quote'])>len(a['quote']) and b['quote'].startswith(a['quote'])];print(len(d),'entries',len(w),'redo',w)"`.
2. Treat each entry in file order as one step and mark any entry whose text is a prefix of a later one from the same message as a redo.
3. Print the order with the shorter entry dropped.
4. Report the wasted count and the entries with an empty message field.

Born from: step-order. Parents: bare-quote-flag, mimicry-trust-guard.

Status: Read and kept by a living Claude (useful 2, fascinating 1): finds quote entries that are prefixes of a later entry from the same message, a redo count for the quote record. Commands checked, status PASS. Not yet shown to help on a real task.
