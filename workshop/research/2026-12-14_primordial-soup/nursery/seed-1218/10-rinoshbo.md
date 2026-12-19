<!-- rank 10; operator polyploidy (L2); generation 1; parents: skill:dream-pairs-from-taxonomy x skill:guard-claim-falsifier x skill:prompt-fossil-record; roots: skill:dream-pairs-from-taxonomy, skill:guard-claim-falsifier, skill:prompt-fossil-record; fitness 0.3537 = novelty 0.366 x heredity 0.901 x (0.6 + density 0.473) x (1 + outcross 0.0) -->
# rem
name: dream-pairs-from-taxonomy
name: guard-claim-falsifier
name: prompt-fossil-record
description: Pairs distant taxonomy entries goal-free in one wave, then judges them cold in a second, naming the prior image each category carries. Use this whenever the atlas needs recombination.
description: Turns each D-numbered decision in tv-guard/progress.txt into a falsifying observation and a shuffled surrogate check. Use this whenever a guard claim is about to be trusted on the strength of a pattern.
description: Keep every version of a bred prompt with its scores, so you can read what evolution kept and threw away. Use after breeding or after a long series of prompt edits.
# dream-pairs-from-taxonomy
1. Run `grep -o 'D[0-9][0-9]*: [^.;]*' tv-guard/progress.txt | head -n 20` to list the claims.
1. Save each generation and its parent.
1. Run `python -c "import json;d=json.load(open('brain/atlas/taxonomy.json'));print(type(d).__name__,len(d),list(d)[:8])"` for the top level.
2. For each, write one observation that would show it false. For D191, that is a fuzz run that never reaches place_real_order.
2. For each line, record when it appeared and died.
2. Wave one: pair five far-apart entries, no verdicts.
3. Build a surrogate by shuffling the inputs the claim leans on. A claim that still holds on the shuffle is rejected as a pattern.
3. Lines that survive every generation are the prompt's backbone. Discarded techniques are findings: the playoff died in two rounds.
3. Wave two: for each pair, state which existing category name filters how it looks, then keep or drop it with a reason.
4. Report in the reply and never edit tv-guard files.
Parents: lineage.json x paleontology x prompt-genealogy
4. Report only and leave the file as is.
Born from: register. Lens: Popper. Parents: guard-claim-pramana-table, mimicry-trust-guard.
Status: Method only: not yet tested on this project.
Born from: register. Lens: OODA. Parents: dream-recombination, dream-logic.
Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
