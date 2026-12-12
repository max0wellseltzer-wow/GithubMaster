---
name: packet-input-catalysis
description: Use this whenever inputs in shared/packets.chain.jsonl need a food and catalyst reading that states what each asks a reader to do and when.
---

# packet-input-catalysis

1. `grep -o '"[A-Za-z_./-]*\.\(md\|jsonl\|py\|toml\)":"[0-9a-f]\{64\}"' shared/packets.chain.jsonl | cut -d'"' -f2 | sort | uniq -c | sort -rn | head -20` counts packets per input path.
2. Paths in all 87 packets are food. Paths in few are candidate catalysts.
3. A chain file used as input, like shared/anchors.chain.jsonl, feeds back, so check closure there.
4. Write each action and trigger. Report dead weight only.

Born from: outside. Lens: Mimamsa. Parents: chain-query, reading-added-words.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
