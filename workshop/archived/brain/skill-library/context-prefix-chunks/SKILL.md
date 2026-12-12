---
name: context-prefix-chunks
description: Add a short line saying where each passage sits before indexing it, so a search can match passages whose own words lack the topic. Use to improve brain/ask.py or any note search.
---

# context-prefix-chunks

1. Prefix each passage with its note title and section. Start cheap, no model.
2. Score before and after with `finder-exam`.
3. Keep only if unseen questions improve.

Parents: Contextual retrieval (Anthropic, from memory) x brain/ask.py's misses on the finder-exam

Status: Method only: not yet tested on this project.
