---
name: evolve-ideas
description: "Improves ideas, designs, names, plans or drafts by running rounds of variation, selection and recombination against an honest scoring rule, with creative moves such as invert, ablate, rescale and squeeze. Use when the user says 'brainstorm', 'give me better versions', 'improve this idea'."
---

# Evolve ideas

Each round: make variants, kill the weakest, recombine the survivors. Evolution exploits whatever you reward, including flaws in the judge, so the scoring rule comes first.

## 0. Set up (one message, ask only what is missing)

- The thing being improved and how many candidates to keep (default 6 at start, 3 survivors per round).
- The scoring rule, written before generating: 3 to 5 criteria the user cares about, each judged on evidence, not on how exciting it sounds. Keep a "would this fail?" test per criterion.
- The budget: number of rounds (default 2). Fix it up front; no moving the goalposts after seeing results.

## 1. The three forces

- **Death (selection).** Score every candidate on the pre-agreed rule and drop the weakest. Score the candidate's merit against a real use or test case, not the effort in it.
- **Recombination.** Take two survivors and swap blocks (A's structure with B's tone, A's mechanism with B's audience). A child that neither parent would have been is where real novelty enters.
- **Mutation.** Change one thing at a time. Credit a mutation only if it beats a blind change of the same size; reward insight, not noise that happened to win.

## 2. Creative moves (each yields candidates; each still needs a way to fail)

- **Invert:** write the opposite of the idea; the inverted behaviour is a test case.
- **Twin:** build the slow, naive version, then ask what the clever one knows that the twin cannot.
- **Ablate:** remove a part and see if anything notices; a part nobody notices is dead weight.
- **Rescale:** change a quantity tenfold (size, price, audience, time) and find where the idea breaks. The break point is the finding.
- **Transplant:** try the idea in another domain where the answer is easy to check.
- **Compress:** find the shorter description that gives the same result; keep that one.
- **Squeeze:** halve the budget and see which parts survive; they are the core.
- **Collide:** pair two unrelated ideas, state the combined claim in one sentence, say what would show nothing happened, and how it can fail. A pairing with no stated way to fail is rejected.

## 3. Keep the judge honest

- Count every candidate generated, and report the count with the winner. "Best of 30" means less than "best of 3".
- Run a noise check: add a few deliberately weak or random candidates. If one wins, the scoring rule is exploitable; fix the rule, do not ship the winner.
- Test the winner on a case it was not selected on.
- Evolution cannot conjure quality the options do not contain. Say so if every candidate is weak.

## 3b. More rules for rounds

- Cross one idea's goal with another idea's hardest limit and see what survives.
- Punish the win: each round, read what the winners share, and ban it next round, along with the obvious answer.
- A child survives only if it beats its parent on the same rule.
- Comparing two answers: show them blind, swap the sides between trials, and call a tie when the choices split evenly.

## 4. Output

Per round: candidates with scores, who died and why, the children, and the survivors. At the end: the winner, its count of rivals, its main weakness, and one change that would test it.

Adapted from GithubMaster harnesses create/evo.md, stay-on-goal/apex.md (creative operators) and stay-on-goal/forge.md (collision step)
