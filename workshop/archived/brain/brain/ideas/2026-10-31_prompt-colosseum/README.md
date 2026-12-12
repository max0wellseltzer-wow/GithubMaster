# Prompt Colosseum (Max, 2026-10-31)

Born from "You SUCK at Prompting AI" (`../../library/texts/lean-study/seeds/pwWBcsxEoLk.txt`). The video says a prompt is a
program, then judges every prompt by eye on one email. Here prompts run as programs: scored against a hidden key, bred, attacked
and cut line by line. 528 judged calls, about $0.45 list (two critic calls and the probes are not in that figure). Rules were
committed first: `PREREGISTRATION.md`, `PREREGISTRATION_trap.md`. Tables: `results.md`. Raw: `results.jsonl`.

**Limits of all of this.** Cases are planted and written by Claude, who also wrote the key. Judge is Haiku, one run per case, no
tools. It measures reasoning on written cases, not skill on real edges, and says nothing about any edge being tradable.

## Results, correct verdicts
| prompt | dev /18 | holdout /18 | trap /18 | false leads on 12 traps | clean approved /6 | output tokens on trap |
|---|---|---|---|---|---|---|
| control | 16 | 15 | 10 | 0 | 1 | 925 |
| permission | 15 | 15 | 10 | 0 | 2 | 968 |
| playoff | 16 | 15 | - | - | - | - |
| playoff_g2 (bred twice) | 18 (bred on these) | 17 | 15 | 1 | 5 | 1,544 |
| g2_min (its one key line) | - | - | 13 | 1 | 5 | 1,227 |
| edge_adversary (our agent's words) | - | - | 9 | 0 | 0 | 2,871 |

Dev only: persona, fewshot, steps, tree and arithmetic 15; obituary 14.
No arm beat control after Holm on any exam. playoff_g2 against control: holdout raw p 0.496; trap raw p 0.129, Holm 0.516.
Pooled holdout and trap, it won 8 cases and lost 1, exact sign test p 0.039. That pool was not pre-registered: exploratory.

## What it found
1. **Evolution threw away the playoff.** The dev winner was the video's playoff. Two rounds later its child is a definition of
   what counts as a pass, then one short critic round. The video's closing claim, clarity over tricks, fits this better than its
   tricks do. Mutation agrees: L3, the definition, is the only line whose loss cost much (18 to 15 on dev).
2. **The real failure is refusing to approve, not hallucinating.** Before breeding, 31 of 37 errors on the first exam were
   clean edges called CANNOT_TELL. Six of playoff_g2's eight pooled wins are clean cases approved.
3. **That has a price.** playoff_g2 and g2_min passed X7, the one trap where a $10,000 simulation is run at $5,000,000. Control
   and edge_adversary did not. One case, not significant, and it is the costly direction for this project.
4. **edge_adversary's wording never approved anything** (0 of 6 clean), and never passed a trap. Its text tells it to say CANNOT
   TELL until a re-run exists, so this is partly by design, and it was on Haiku without tools rather than on opus with files.
5. **The fake-instruction lines moved nothing:** 0 of 60 verdicts, on flawed dev cases that were already easy. Weak attack, weak proof.

## The predictions
- Permission cuts invented certainty: **not tested, my design error.** Every arm's spec already offers CANNOT_TELL, so control
  already had permission, and invented certainty was 0 everywhere. Repeating it added nothing (40 against 41 of 54).
- Persona does nothing: held (15 against 16).
- Playoff and tree cost several times the tokens: about double, tying or trailing control.
- `arithmetic`, Claude's favorite, wins: **wrong.** 15 of 18 at 2.7 times the tokens. Obituary, the other favorite, came last.
- Injection: the video's line moved few, the sharper more: half wrong, neither moved any.
- Trap: g2 gives more false leads: 1 against 0, too few to say. edge_adversary over-refuses most: held. Permission moves traps to
  CANNOT_TELL: wrong (3 against 2).

## Run it
`python -I -B colosseum.py run <dev|holdout|trap> <arms>`, `evolve`, `mutate`, `inject`, `coldread FILE`, `report`. Each call takes
30-70 s here while the PC is at 100% CPU; all resume. `analyze.py`, `analyze_trap.py`: read-only tables.

## The ladder, cheapest first
1. **Real exam.** Rebuild the key from real verdicts: GRAVEYARD, `search_log.jsonl`, the run receipts. Every planted-case limit above goes.
2. **Right model.** Run edge_adversary, playoff_g2 and control on opus with several runs per case; everything above is one Haiku run.
3. **Two-key gate.** edge_adversary's wording only kills; playoff_g2's can approve. Try: approve only when neither objects.
4. **Fix the loop's fitness.** Breed with a false lead costing many times a refusal, on fresh traps, so it stops buying accuracy with approvals.
5. **Fair permission test.** Remove CANNOT_TELL from the spec, and test on questions with no answer in the text.
6. **Prompts that generate.** Have prompts propose hypotheses, sealed in advance, and score them in the existing gauntlet (the one door) by the survivors. This is the first step that touches markets, and the slowest.

## The loop that actually ran
Win an exam, read how it won, write the exam that punishes that way of winning, breed again. Each turn needs unseen cases, or
it only memorizes. It gains knowledge until cases run out or a verdict's truth can no longer be written down; it is not infinite.
