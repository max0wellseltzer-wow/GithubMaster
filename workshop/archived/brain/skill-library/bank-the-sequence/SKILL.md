---
name: bank-the-sequence
description: Save computed sequences from code and look them up in outside references. Use this whenever a function returns integers in order, such as counts per input size.
---

# bank-the-sequence

1. Run the function for sizes 1 to 10 and save the output to a scratch file.
2. Run `python ../protocol-kit/scripts/pk.py oeis N1 N2 N3 ...` for the query URL.
3. Open the URL, or search by hand if no network, and note any match.
4. Record a match as KNOWN, and a non-match only as not found by that query.

Parents: lru-cache (keyed store of computed results) x crispr-errata-immunity (bank past signatures) x STEERING

Status: Method using protocol-kit's commands; not yet tested on this project.
