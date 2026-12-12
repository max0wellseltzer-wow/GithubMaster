---
name: high-precision-rerun
description: Rerun a numerical result at doubled precision and report which digits changed. Use this whenever a number is quoted to more than ten digits.
---

# high-precision-rerun

1. Find the script that produced the number and its precision setting.
2. Rerun with mpmath or Python fractions at doubled precision.
3. Print both and the first digit that differs.
4. Quote only the stable digits, using `pk.py digits VALUE ERROR`.

Parents: precision-domain (compare against exact math) x computational-physicist (convergence under refinement) x VERIFY second independent route

Status: Method using protocol-kit's commands; not yet tested on this project.
