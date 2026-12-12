---
name: error-threshold
description: Eigen's error threshold made runnable - the critical copying-error rate ln(sigma)/L above which a master sequence melts into mutants, a quasispecies simulation on the sharp-peak landscape showing persistence below and loss above it, and a practical estimator for chains of rewrites (paraphrase hops, summaries of summaries, prompt hybrids of hybrids, lossy format conversions) that measures per-hop retention of the original's key tokens and estimates how many hops are safe before the information is effectively gone. Use this whenever Max chains rewrites, re-summarises or re-hybridises prompts or documents, asks how many generations of copy-of-a-copy are safe, wants to know why a long relay of edits drifted from the source, or sizes how much a prompt can carry before errors swamp it. Pairs with mullers-ratchet, word-sex, living-prompt, prion-guard and diff-patch.
---

# error-threshold

Seed: **mutation x prompt hybrids of hybrids**. Eigen 1971 ("Selforganization of matter and the evolution of biological macromolecules", *Naturwissenschaften* 58) treats a master sequence of length L with replication advantage σ, copied with per-site error rate μ. The master survives only while σ(1-μ)^L > 1, so the **critical rate is μ_c = 1 - σ^(-1/L) ≈ ln(σ)/L**. Beyond it the population becomes a cloud of mutants and the information is gone, however fit the master was. Ignoring back mutation, the master's equilibrium share is x0 = (σQ - 1)/(σ - 1) with Q = (1-μ)^L. **These formulas are from memory - verify against Eigen 1971 and Nowak 2006, *Evolutionary Dynamics*, ch. 3.** A chain of rewrites works the same way. Each hop is a copy with errors, and the longer the content (L key facts), the lower the per-hop loss it can tolerate.

## The tool (ships with this skill)

`eigen.py` - pure stdlib, seeded, selftest 7/7 (about 3 s):

```
from eigen import critical_rate, quasispecies, find_transition, chain_retention
critical_rate(sigma=10, L=50)              # exact 1 - sigma^(-1/L) and approx ln(sigma)/L
quasispecies(10, 50, mu=0.03)              # master share, Hamming-class distribution, no-back-mutation x0
find_transition(10, 50)                    # bisection: simulated rate where the master drops below 1%
r = chain_retention(original, [hop1, hop2, ...], keys=None, floor=0.5, sigma=2.0)
r["retention"], r["per_hop"], r["Q"], r["safe_hops"], r["lost_at_hop"], r["max_keys_with_refresh"]
python eigen.py chain ORIGINAL.txt HOP1.txt HOP2.txt ...
```

- The simulation is the deterministic quasispecies equation, reduced exactly to Hamming classes 0..L on the sharp peak. It includes back mutation and needs no sampling noise.
- **Keys.** By default the key tokens are the original's words of 4 or more letters plus any token with a digit, minus stopwords. Pass `keys=[...]` to name the facts that matter.
- **Hops.** Q is the geometric-mean per-hop fidelity. `safe_hops` = floor(ln(floor)/ln Q), or `None` when nothing was lost.
- **Eigen view.** With per-key loss u = 1 - Q, a chain that checks every hop against a reference with advantage σ can hold at most ln(σ)/u keys. `over_threshold` flags a key set larger than that.
- Selftest numbers (σ = 10, L = 50). μ_c is 0.0450, against ln σ/L = 0.0461. The master share is 0.246 at 0.5·μ_c (formula 0.245) and 2e-13 at 1.5·μ_c. The simulated transition sits at 0.0436. A planted chain dropping about 15% per hop gives Q 0.864 and 4 safe hops. A chain that only rewords and reorders reports nothing lost.

## Uses and limits

Run it before trusting a relay of summaries, a prompt evolved through many hybrid generations, or a document converted through several formats. If `safe_hops` is smaller than the planned chain, re-anchor to the original every few hops. That re-anchoring is σ, the selective advantage of the master. Retention counts surface tokens. A paraphrase that keeps a fact in different words reads as a loss, and a token that survives with its meaning flipped reads as kept. So pass explicit `keys` for the facts that matter, and treat the result as a lower bound on drift, not a semantic judgement. The ln(σ)/L law is the small-μ, sharp-peak, infinite-population result. Finite populations and smooth landscapes blur the transition.
