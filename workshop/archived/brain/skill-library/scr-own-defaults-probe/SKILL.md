---
name: scr-own-defaults-probe
description: Applies the short-form screener wrapper's own promises to itself by calling args_for on the cases its docstring describes. Use this whenever a convenience wrapper claims defaults and pass-through and you need the cases it fails.
---

# scr-own-defaults-probe

1. Run `python -c "import sys;sys.path.insert(0,'tools');import scr;print(scr.args_for(['pages']));print(scr.args_for(['pages','--x']));print(scr.args_for([]))"` from the repo root.
2. Check line one against the three defaults named in the `tools/scr.py` docstring (cache, screens, out-dir).
3. Check line two passes through untouched, as promised.
4. Line three prints an empty list, so no arguments hand the CLI nothing, which the docstring does not describe. Report that gap and any case that fails.

Born from: self-measure. Parents: probe-kit, convergence-detector.

Status: Read and kept by a living Claude (useful 2, fascinating 1): calls a wrapper on the cases its own docstring promises and reports the undescribed one; a checkable probe. Commands checked, status PASS. Not yet shown to help on a real task.
