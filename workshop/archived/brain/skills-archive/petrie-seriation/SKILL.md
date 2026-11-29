---
name: petrie-seriation
description: Put undated versions or notes in their most likely order the way Flinders Petrie ordered graves by pottery styles - features are each file's distinct non-blank lines (CRLF-blind) or a 0/1 presence matrix, similarity is Jaccard, the order comes from spectral seriation (the Fiedler vector of the similarity Laplacian, by power iteration), and Petrie's test scores it - the share of features present in ONE unbroken run - against the given file-name order and against random orders, listing the features that still break into pieces; --anchor fixes which end is first. Use this whenever Max finds several copies of a script, skill, prompt or config with lost or untrusted dates and asks which came first, wants the lineage of scratch copies rebuilt, or needs to order undated notes or exports. Pairs with glottochron, lineage-ledger, superposition and speciation.
---

# petrie-seriation

OUT THERE extra (archaeology).

## The pitch [IMAGINED]

Flinders Petrie had hundreds of undated graves. He ordered them so that each pottery style appeared in one unbroken stretch of the sequence, since styles appear, persist and vanish. That gave relative dates with no inscriptions at all. Scratch copies of a script are graves, and their lines are pottery.

## The mechanism [REAL]

Robinsonian seriation through the spectral relaxation: order by the Fiedler vector of L = D - S. The tool uses power iteration on (cI - L) with the constant vector projected out, in pure Python, up to 400 items. Petrie's contiguity criterion is the score, with a random-order null. Selftest evidence: 8 versions of a file, each dropping its oldest line and adding a new one (the way a rolling config or skill drifts), were shuffled. The tool recovered **the exact true order v0..v7**, with contiguity 1.0 against a random mean below 0.8. On 2026-10-16 the rescue of scratch work found three undated copies of a hand-written tests.json helper (L_code_tests evidence: "3 hand copies"). Ordering such copies is exactly this job.

Closest live skills and why they differ: glottochron dates when TWO copies split, from a retention rate. superposition checks time order WITHIN one log. lineage-ledger records births it was told about. None orders N undated items from content alone. metaphor.py: BUILD.

## Procedure

1. Put the copies in one folder, or list them: `python seriate.py copies\ --anchor known_oldest.py`.
2. Read the order and the contiguity score. Near 1.0, with random orders far lower, means a trustworthy sequence. The broken features are lines that came, went and came back (reverts or merges).
3. The direction needs `--anchor`. Seriation alone cannot tell first from last.

## Tool

```
python seriate.py DIR_OR_FILES ... [--anchor NAME] [--json]
python seriate.py --matrix presence.csv
python seriate.py --selftest
```
Output (demo: 8 shuffled sliding-window copies a..h): `order: copy_f -> copy_a -> copy_g -> copy_h -> copy_d -> copy_c -> copy_b -> copy_e` (exactly v0..v7) and `Petrie contiguity 1.0 (given order 0.25, random mean 0.26, share of random orders at least as contiguous 0.0)`.

Selftest: 7 checks (true order recovered, perfect contiguity, random orders less contiguous, the anchor flips direction, a broken run counted, file features, matrix read). **Planted 1, caught 1.** Keeping the given order instead of the Fiedler order failed 3 checks.

## Limits

One branching history (two lines of development) has no single good order; the broken features show it. Power iteration can be slow to separate near-equal eigenvalues.

Pairs with glottochron, lineage-ledger, superposition and speciation.

## Provenance

`skill-foundry dry run 2026-10-16: petrie-seriation: PASSES ALL GATES`. Finder top hit: k-means, norm 0.17.
