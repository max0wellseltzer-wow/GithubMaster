---
name: seal-unrecorded-behavior
description: Checks the LP-001 seal for dates and fields, then drafts off-goal behavior descriptors it never records. Use this whenever a sealed record scores a goal but may hide what else happened.
---

# seal-unrecorded-behavior

1. Run `python -c 'import json;d=json.load(open("living_prompts/LP-001/seal_2026-10-09.json"));print(list(d) if isinstance(d,dict) else type(d))'` to list top-level keys.
2. Run `grep -o '2026-[0-9][0-9]-[0-9][0-9]' living_prompts/LP-001/seal_2026-10-09.json | sort | uniq -c`. Any date after 2026-10-09 contradicts the seal.
3. Check the keys for off-goal descriptors such as output length, tools used or refusals. List the absent ones.
4. Propose descriptor fields in the reply only. Do not edit the seal.

Born from: negative-space. Lens: Novelty search. Parents: stated-three-ways-seal-check, manifest-unrecorded-fields.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
