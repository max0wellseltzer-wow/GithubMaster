---
name: matrix-lite
description: Small dense linear algebra in pure Python - matmul, transpose, identity, inverse (pivoted Gauss-Jordan, raises on singular), solve, Cholesky (raises if not positive definite), determinant, and symmetric eigen-decomposition (cyclic Jacobi, raises on non-symmetric). Use this whenever a stdlib-only tool or script needs to invert a covariance, solve normal equations, check positive-definiteness, take principal components or multiply small matrices without numpy. Split out of hac-regression, black-litterman, cov-shrinkage and adf-test; eigh backs dark-matter.
---

# matrix-lite

This is the linear algebra that several skills each wrote their own copy of, now in one place.

## The tool (ships with this skill)

`matrix_lite.py` - pure stdlib, selftest 7/7:

```
from matrix_lite import matmul, transpose, identity, inv, solve, cholesky, det, eigh
w, V = eigh(cov)          # eigenvalues descending; COLUMN j of V is the eigenvector for w[j]
w, V = eigh(cov, k=3)     # top 3 only
```

`eigh` is cyclic Jacobi rotation (Golub & Van Loan, "Matrix Computations", sec. 8.5; rotation formulas follow Numerical Recipes `jacobi` - from memory, verified here by the selftest reconstructing A = V diag(w) V' to 1e-9 and checking V'V = I). It rejects a non-symmetric matrix rather than silently symmetrising it.

## Uses and limits

It's fine up to about 100×100 matrices (`eigh` up to ~60×60 before it gets slow - each sweep is O(n^3) in pure Python). For anything bigger or ill-conditioned, use numpy outside the stdlib-only tools.
