---
name: skill-bet-sealed
description: Pre-registers a sealed, hashed bet (failure, cause, fix, pass line, risks) before changing a skill, hook or setting, and settles it after. Use before a skill eval loop, a benchmark or A/B test, or any change judged by measuring.
---

# Skill bet (sealed)

Moving the goalposts is the easiest way to fool yourself: look at results, then decide what "good" meant.
A sealed bet is written and hashed before any run. Afterwards it is judged against what it said, not what
anyone now wishes it said. Light version: `idea-card-write`.

## Part 1: write the bet (before any run)

Fill every field. Ask the user for any you cannot fill; offer your guess with each question.

```
BET: <skill or piece name>            date: <YYYY-MM-DD>
failed:    the evidence of the problem, quoted or measured (not a feeling)
cause:     why it fails, as best known now
fix:       what the change or new skill does about the cause
level:     text | memory | tool | setting | hook | gate | guard   (how strongly it acts; see below)
measure:   the exact test: which prompts or questions, how many runs each, with and without
pass line: the number that counts as success, fixed now, e.g. "with-skill passes 5 of 5, baseline 2 of 5 or less"
fixes:     the test prompts it should turn from fail to pass
risks:     at least one prompt that might get WORSE because of it
variants:  how many versions will be tried (trying 10 and keeping the best one is a different bet than trying 1)
```

Seal it. Save the bet as `BET.md`, then:

```bash
sha256sum BET.md | tee BET.sha256
```

Tell the user the first 12 characters of the hash. Do not edit BET.md after this.

If the bet is about a GithubMaster piece measured on its bench, use the bench's own bet command instead, which
seals the same fields:
`python -B {{GHM}}/workshop/bench/evolveGHM.py bet <sheet> <arm> --piece <kind/thing/variant> --level <level> --failed "..." --cause "..." --fix "..." --fixes q1,q2 --risks q3`

## Part 2: settle the bet (after the runs)

1. Check the seal: `sha256sum -c BET.sha256`. If it fails, say so first: the bet was changed.
2. For each prompt in `fixes` and `risks`, write: before (fail/pass), after (fail/pass).
3. Verdict:
   - **EFFECTIVE**: pass line met, no `risks` prompt got worse.
   - **PARTLY**: some `fixes` flipped, pass line not met.
   - **MIXED**: pass line met, but a `risks` prompt got worse.
   - **NO EFFECT**: nothing flipped.
   - **HARMFUL**: more got worse than better.
4. Next step for each verdict: keep / try again at the same level / move one level up / undo.
   Give the undo command (e.g. `git revert <sha>`), but do not run it: the user decides.

## Levels, weakest to strongest

text (a line in a prompt) -> memory (a saved note) -> tool (a script it can call) -> setting -> hook (runs
by itself) -> gate (blocks the end of a session) -> guard (refuses the action). After two misses at one
level, the next bet should move up one level, not repeat the same level with new words.

## When

Pre-register a falsifiable bet before building or changing a skill, hook or setting - the failure seen, its cause, the fix, the pass line, the risks and the number of variants to try - then seal it with a sha256 hash so the target cannot be moved after the results come in. Use before a skill-creator eval loop, before a benchmark or A/B test, and whenever someone will judge a change by measuring it. Settles the bet afterwards as EFFECTIVE, PARTLY, NO EFFECT or HARMFUL.
