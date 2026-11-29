---
name: nelder-mead
description: Derivative-free Nelder-Mead simplex minimizer in pure stdlib - minimize any f(list) -> float with no gradient (likelihoods, loss surfaces, fitted parameters), with the stop rule and contraction rule as explicit parameters. Use this whenever Max needs to fit parameters by maximum likelihood, minimize a loss with no derivative, or tune a few continuous knobs of a model. Split out of garch-vol and hawkes (both now import it); pairs with anneal for bumpy landscapes.
---

# nelder-mead

Keep a simplex of n+1 points and repeatedly replace the worst one by reflecting, expanding or contracting it through the centroid of the others. When nothing improves, shrink the simplex toward the best point. It needs only function values, so it works on likelihoods and losses with no gradient.

## The tool (ships with this skill)

`nelder_mead.py` - pure stdlib, selftest 7/7:

```
from nelder_mead import nelder_mead
x, fx = nelder_mead(f, x0, step=0.5, tol=1e-9, max_iter=2000,
                    x_tol=None, outside_contraction=True)
```

- `x_tol=None` stops as soon as the f-values agree within `tol*(1+|f_best|)`. A number also requires every vertex to lie within `x_tol` of the best point. garch-vol passes 1e-6.
- `outside_contraction=True` tries the classic outside contraction toward the reflected point. `False` always contracts toward the worst point, which is what hawkes uses.
- garch-vol and hawkes keep their own `nelder_mead` wrappers with their original defaults, so their results are bit-identical to before the split.

## Uses and limits

- It finds a local minimum, not the global one. Restart from several points, or polish by restarting from the optimum with a smaller `step`, as hawkes does.
- It is unconstrained. Enforce bounds by reparametrizing, for example `exp` for positive values and `logistic` for values in (0,1), as garch-vol and hawkes do.
- It is slow in high dimensions (more than about 10). Beyond that, use a gradient method.
- Return `inf` for invalid points rather than raising. A NaN objective confuses the ordering.
