---
name: rule-miner
description: Mine the standing rules hidden in Max's prompts - extract rule-shaped sentences (always/never/must/stop/don't/I need you to/make sure/from now on/be upfront/literally) from every session transcript, merge near-identical ones, cluster by shared content words, and with --gate apply the ESSENTIALS GATES (recurs in 2+ sessions, enforced by a correction word, orphaned = no existing skill covers it per skill-finder) to show which rules deserve a new skill. Use this whenever Max asks what rules he keeps repeating, which corrections never became a skill, wants an essentials filter over his prompts, or before writing a rule into memory or a skill. Pairs with prompt-genealogy, skill-finder, scar-to-rule and collision-registry.
---

# rule-miner

A rule Max has to say twice is a rule nothing is carrying. This reads Max's real prompts (prompt-genealogy's reader), cuts them into sentences, keeps the rule-shaped ones, merges near-copies (content-word Jaccard >= 0.8), and clusters the rest with leader clustering on words that are not everywhere, so one common word cannot chain everything into a single blob.

## The tool (ships with this skill)

`rule_miner.py` - pure stdlib + sibling skills (prompt-genealogy, skill-finder), selftest 8/8:

```
python rule_miner.py                          # clusters, most-repeated first
python rule_miner.py --gate                   # + G1 recurs / G2 enforced / G3 orphaned, ESSENTIAL first
python rule_miner.py --only-essential --top 15 --quotes 4
python rule_miner.py some.jsonl --gate --covered 12 --skills DIR
```

Gate marks print as `G+++` (recurs, enforced, orphaned). ESSENTIAL = all three; `covered` = recurs and enforced but a skill already scores above `--covered` (default 12, skill-finder's TF-IDF score); `drop` otherwise. Each cluster shows its top skill hit and up to `--quotes` dated, redacted evidence quotes.

## Uses and limits

The output is a shortlist for a human read, not a ruling: keyword triggers miss rules phrased as questions or examples, "literally"/"stop" also fire on ordinary prose, and the coverage gate is word overlap - a skill that carries the rule in different words reads as orphaned, and a skill that merely shares words reads as covered. Tune `--covered` by checking a few clusters. Read the quotes before acting on any cluster.
