---
name: default-mode-wander
description: Random-walks a keyword-similarity graph of Max's past prompts from the node nearest a subject and surfaces the most-visited old ideas least related to it, with the bridge path. Use this whenever Max wants a mind-wandering jump to forgotten old ideas from a current topic. Pairs with free-association, levy-flight, intrusive-thought and pov-core.
---

# default-mode-wander

A **subconscious** lens modelled on the brain's default-mode network, the mind wandering when nothing pulls it. Each past prompt (split at `### ` headings) becomes a node of its top 15 content words, linked to others by Jaccard similarity. The walk starts at the prompt nearest the subject and follows links at random, weighted by similarity. With probability 0.05 per step it teleports back to the start. It is seeded so it repeats. Surfaced ideas are the most-visited prompts weighted by how unrelated they are to the subject, each with its hop count and the words of its last hop.

## The tool (ships with this skill)

`default_mode_wander.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. The corpus defaults to `C:/Autotrade/MAX_PROMPTS_*.md` (read-only; the root can be set with the `AUTOTRADE_ROOT` environment variable). Options: `--opt corpus=<file|dir|glob|literal>`, `--opt steps=400`, `--opt seed=0`, `--opt link=0.05`, `--opt top=5`.

```
python default_mode_wander.py "the screener rules and the skills"
python default_mode_wander.py --selftest
```
Example (real archive): `WANDERED to idea P22#89 (22 visits, similarity 0.00, 2 hop(s) via 'going'): keep going, don't stop until all are done`

## Uses and limits

- Use it when a topic feels exhausted, to pull an old forgotten prompt back into view. free-association walks words, this lens walks whole prompts.
- Short prompts share common words ("going", "keep"), so some wanders are shallow. Raise `link` for stricter bridges or change `seed` for another walk.
- It only knows what is in the archive files. Prompts never archived cannot be reached.
