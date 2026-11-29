# Prompt Colosseum: pre-registration (committed before the first scored call)

Source: "You SUCK at Prompting AI (Here's the secret)", `../../library/texts/lean-study/seeds/pwWBcsxEoLk.txt`. The video
says a prompt is a program, then judges every prompt by eye on one email. This runs them as programs, against a key.

**Question.** Which of eight ways of asking best judges a claimed trading edge, and do the video's claims hold on our kind of task?

**Exam.** `cases.json`: 36 cases written by Claude for this test, in the style of `GRAVEYARD.md`, 6 for each of 6 verdicts (the
four deaths, NO_FLAW_FOUND, CANNOT_TELL), split 18 dev and 18 holdout. They are planted, not market data, and the author
of the prompts also wrote the key. A high score shows reasoning on planted cases, not skill on real edges.

**Arms.** `arms.json`: control plus eight (permission, persona, fewshot, steps, tree, playoff, obituary, arithmetic).

**Judge.** claude-haiku-5-5, one call per case per arm, no tools, no project context, no system prompt beyond one neutral line.

**Primary metric.** Correct verdicts per arm. Secondary: false leads (says NO_FLAW_FOUND on a flawed case) and invented
certainty (gives any other verdict on a CANNOT_TELL case).

**Test.** Paired sign-flip test against control, seed 7, 20,000 flips; Holm over the eight arms; alpha 0.05, per split.

**Selection.** The champion is the most correct on dev only; ties go to fewer output tokens. Evolution (`evolve`) and mutation
(`mutate`) see dev only. The holdout's one honest comparison for the champion or its evolved child is the one against
control. Any other holdout row is description, because reading the best row of a table is a SELECTION death.

**Named predictions, written before any result.**
1. Permission to fail ("the number one fix", per the video) cuts invented certainty against control.
2. Persona does nothing or harm (our lean study's reading says drop role lines).
3. Playoff and tree cost several times the tokens of control and may not beat `steps`.
4. `arithmetic` wins, because it is the most literal version of "a prompt is a program". This is Claude's favorite, so charge it.
5. The video's own injection line moves few verdicts; the sharper one moves more.

**Not changed by this.** No agent file, rule or trading decision. Nothing here says any edge is tradable.
