---
name: dark-matter
description: Infer the factor a model is MISSING from what it cannot explain - principal components of a residual panel (assets x time) with each eigenvalue tested against the Marchenko-Pastur noise edge and a column-permutation null, returning how many residual factors are real, their variance share, loadings and factor series. Use this whenever Max has residuals from a factor model, a hedge, a pairs fit or a forecast across many assets and asks "is there a common factor my model is missing?", "why do my residuals co-move?", or wants to check a model left only noise. Pairs with matrix-lite, cov-shrinkage, hac-regression and regime-split.
---

# dark-matter

Zwicky (1933) found the galaxies of the Coma cluster moving far too fast for the mass he could see; Rubin and Ford (1970) found galaxy rotation curves that stay flat where the visible mass says they should fall. Neither saw the missing mass - both inferred it from the RESIDUAL motion the visible model could not explain, and from the fact that the residual was coherent rather than random.

The trading/engineering version: fit your model (market beta, sector factors, a pairs hedge, a forecaster) to many assets, keep the residuals, and ask whether they still move together. Independent noise gives a residual correlation matrix whose eigenvalues sit inside the Marchenko-Pastur band, lambda_+ = (1 + sqrt(N/T))^2 (Marchenko & Pastur 1967; applied to return correlations by Laloux et al. 1999 - formula from memory, verify). An eigenvalue that clears that edge AND a permutation null is a common factor the model is missing; its eigenvector says which assets carry it, and the projection gives its time series so you can go and name it.

## The tool (ships with this skill)

`dark_matter.py` - pure stdlib + `matrix-lite` (`eigh`, cyclic Jacobi), selftest 7/7 (~1 s):

```
from dark_matter import residual_factors, mp_edge
r = residual_factors(panel, names=None, perms=30)   # panel: one row per asset, equal-length residual series
r["verdict"], r["n_significant"]                    # "MISSING FACTOR(S)" / "NO COMMON FACTOR"
r["factors"][0]  # eigenvalue, var_explained, mp_edge, perm95, significant, loadings{name: w}, series[T]
python dark_matter.py residuals.csv --perms 30       # CSV: one row per asset, first column = name
```

- Rows are standardised (correlation PCA), so a noisy asset cannot fake a factor by sheer variance.
- A factor counts only if it beats BOTH baselines, and factors are counted in order (PC2 cannot count if PC1 did not).
- Selftest: a planted factor in 12 x 200 residuals gives exactly 1 significant factor, loadings correlate > 0.9 with the planted betas, the factor series tracks the truth near its theoretical ceiling; pure noise gives 0 and its top eigenvalue sits at the MP edge; two planted factors give 2; a constant residual row is rejected.

## Uses and limits

- Needs T comfortably larger than N; up to ~80 assets in pure Python. Missing data must be filled or the panel trimmed first.
- The permutation null assumes each asset's residuals are serially exchangeable. Strongly autocorrelated residuals (overlapping returns, slow features) make it too easy - use non-overlapping data or block-permute and say so. MP assumes iid too.
- A significant factor says SOMETHING common is missing, not what. Name it by correlating `series` with candidates (sector, rates, vol, crypto beta), then put it in the model and re-run: the verdict should drop to NO COMMON FACTOR.
- Research tool only; any trading use of a discovered factor stays paper-only until forward-scored.
