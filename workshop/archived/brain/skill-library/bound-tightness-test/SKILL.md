---
name: bound-tightness-test
description: Check whether a claimed upper bound is attained, to see whether it is tight or empty. Use this whenever a bound is proved and its sharpness is asserted.
---

# bound-tightness-test

1. Define the quantity and its bound.
2. Search inputs that maximize the ratio, using a grid and a local optimizer.
3. Print the best ratio found.
4. If the best is far from 1, report the bound as loose by that factor and untested for tightness.

Parents: theoretical-computer-scientist (tight versus loose bounds) x titration (find the extreme input by search) x S3 push to the break

Status: Method only: not yet tested on this project.
