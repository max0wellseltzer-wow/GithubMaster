# Breed the hypothesis-maker, not the hypotheses (seed, 2026-11-05)

A cross, made the way `2026-10-27_how-ideas-reproduce.md` says: the goal of one parent and the hardest limit of the
other, never an average, both named. Asked for by Max on 2026-11-05: "pick the most fascinating prompt to breed the
brain with something fascinating in autotrade that will likely make us very rich or at the forfront of computer
science and beyond." It runs as `living_prompts/LP-007_breed-the-hypothesis-maker.md`; this seed is its home in the brain.

## Parents
- **Goal** from `2026-10-31_prompt-colosseum/README.md`, ladder step 6: "Prompts that generate. Have prompts propose
  hypotheses, sealed in advance, and score them in the existing gauntlet (the one door) by the survivors. This is the
  first step that touches markets, and the slowest." The ladder ran its real exam, Opus traps, breeding, permission test
  and a rewrite stage (`2026-11-01_ladder/ladder.log`; the two-key gate, step 3, never ran) and wrote eight
  hypotheses that nobody scored. `2026-11-02_idea-decisions.md` marked scoring them LATER ("decisive but
  heavy") and the colosseum HOLD; Max's ask today reopens this line for this prompt only.
- **Hardest limit** from `plans/research/BRIEF_FINDINGS_2026-11-05.md`, finding 2 (Gencay, arXiv:2608.27734): a
  complete trial ledger plus deflation rejected every LLM-discovered strategy; a leaky oracle at Sharpe 35 passed
  deflation completely; a search of 10^4 faces a bar 1.5x higher. So: the generator never sees an outcome before it
  writes, and every hypothesis is charged, scored or not. Finding 3 adds the method: online (LORD++), never BH.

## The crossing word
`symbiogenesis` again, as in `expemory`: the colosseum's breeding loop takes the research brief's ledger in for good.
A prompt is a program (the video the colosseum came from); a program that writes hypotheses is a generator; a generator
has a fitness only if its whole output is on a ledger that was written before any score. The thing selected is one
level above where Gencay looked.

## What runs today (receipts in the LP's run log)
- `living_prompts/LP-007/ledger.py`: the hash-chained trial ledger (generator, propose, score, note rows; the tail
  anchored in `head.txt`), fitness by `blocks/pacing.py`'s LORD++ (the repo already had the implementation the brief's
  section 2.9 could not find; this gives it a stream and an audit), a placebo and a pure-noise comparison with Holm over
  the generators, and a selftest that also shows BH flipping a past decision when later nulls arrive, which an
  append-only chain cannot allow.
- `living_prompts/LP-007/ledger.jsonl`: the ladder's eight hypotheses as the first sealed rows (generator g0, status OWED).
- The same day an adversarial review (three finders, two refuters per finding) confirmed 18 defects in the first
  version, among them a text character that made the ledger unreadable, a truncated tail that passed verification, and
  unscored hypotheses dropped from the stream instead of charged; all are fixed in v2 and each has a selftest line.

## What it needs to ripen
- LP-007.1: score g0's eight on the PC through the gauntlet (no model spend).
- LP-007.2: three generator prompts bred for three rounds, within a cap Max sets.
- Bud, if it holds: a card under plans/PLANactive.md section 23 or 27 (fake edges, overfitting, luck, by the router in
  `PLANS_IN_USE.md`), and, on Max's yes, the rows move to `shared/agent_actions.chain.jsonl`, the empty chain the brief
  names as the missing trial ledger.
- Compost, if after three rounds no generator beats the placebo and noise earns as much as the winner: keep the ledger
  and the finding (it would be Gencay's result one level up), retire the breeding.
