---
name: residuals-for-located-root
description: Print the residual of every claimed root or fixed point by substituting it back into the defining equation. Use this whenever a root, zero or fixed point is reported as located.
---

# residuals-for-located-root

1. Write the defining equation f(x)=0 exactly as the source states it.
2. Substitute the claimed root at working precision and at doubled precision, and print both residuals.
3. Run `python ../protocol-kit/scripts/pk.py digits VALUE ERROR` to print only the digits the error certifies.
4. If the doubled precision residual is larger than the first, flag the root as unstable and stop.

Parents: numerical-analyst (backward error and conditioning) x titration (bracketing a crossing) x VERIFY residual printed

Status: Method using protocol-kit's commands; not yet tested on this project.
