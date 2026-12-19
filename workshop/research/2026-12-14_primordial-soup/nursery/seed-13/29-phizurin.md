<!-- rank 29; operator reassortment (L3); generation 1; parents: skill:word-sex x piece:guard.canary; roots: piece:guard.canary, skill:word-sex; fitness 0.2862 = novelty 0.389 x heredity 0.594 x (0.6 + density 0.477) x (1 + outcross 0.15) -->
# wonary
---
name: word-sex
description: Breed two words into offspring words - the 1-to-1 reproduction operator applied to language. Two parents cross over at vowel-group seams (smoke x fog -> smog, breakfast x lunch -> a brunch-like child) and only pronounceable, novel offspring survive. Use when Max wants a name, a portmanteau, a coinage, a product/skill/project name, a blend of two terms, or to demonstrate that "anything can reproduce"; and as the worked 1-to-1 example of the cross-pollination method (CROSS_POLLINATION_SKILLS). Also (formerly phrase-sex) - "Breed two phrases or sentences into offspring phrases". Also (formerly number-sex) - "between"; "Breed two numbers into offspring numbers". Pairs with fascination-forge.
---
guard.canary: proves one guard still refuses the bad input it exists for, in a copy of the workspace (canary.py).

    python <GithubMaster>/loadout/checks/guard/guard.canary/install.py <repo>

Adds nothing to settings: it copies canary.py to .claude/hooks/ so a workspace can run it on demand. Stacks on
anything. Safe to run again.
## The tool (ships with this skill)

`word_sex.py` is the implementation - pure stdlib, deterministic, with a selftest that reaches a real portmanteau and proves the pronounceability gate can fail:

```
python word_sex.py skill sex            # ranked offspring (word <tab> score)
python word_sex.py breakfast lunch 5    # top 5
python word_sex.py --selftest           # 6/6 (incl. smoke x fog -> smog; gate rejects a consonant pile-up)
## The method behind it (reproduction as a combination operator)

This is one entry in a larger idea: how a thing REPRODUCES dictates how two parents combine. Sexual recombination = crossover → one novel offspring (`word-sex`). Pollination = broadcast one trait across many (broad-coverage skills). Grafting = scion on rootstock. Conjugation = a portable "plasmid" capability passed laterally. Reassortment = swap whole modules. See `CROSS_POLLINATION_SKILLS_2026-10-13.md` for the full operator library and the graded candidate catalog.
## Honest limits

It is a creativity generator, not a lexicon: offspring are candidates to pick from, not guaranteed real words, and the vowel-seam rule reaches many but not all classic portmanteaus (it cuts after vowel groups, so pre-vowel cuts like "br" + "unch" are out of reach). Pick the child you like; it does not grade meaning.
