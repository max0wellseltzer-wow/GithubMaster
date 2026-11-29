---
name: container-image-instances
description: An environment "image" without containers - capture prints a JSON fingerprint of Python version, platform, float limits, encodings, flags, time zone, every installed distribution and version, the NAMES (never values) of environment variables, and sha256 of chosen files or folders (CRLF folded); diff compares two fingerprints and classes each difference CRITICAL (python minor, platform, package changed or removed, tracked file changed) or MINOR (micro version, package added, env-var name, time zone), verdict IDENTICAL / COMPATIBLE / DRIFTED. Use this whenever a result must be reproduced on another machine or session, the PC and a cloud runner disagree, Max asks "is this the same environment?", or before trusting that many runs used one setup. Pairs with clone-check, receipt-vault, cold-replication and windows-gotchas.
---

# container-image-instances

Catalogue name: `container-image-instances` (#93; #89 in the 2026-10-13 doc, "one image to many identical instances"). Per the 2026-10-16 spec: an environment fingerprint and diff, no containers.

## The problem

CATALOG_JUDGED.md row 93 (2026-10-16) is PARTIAL. clone-check proves a copy of code or data is faithful, but nothing pins the interpreter and libraries the code ran under. The PC runs CPython 3.13 on Windows (a real capture on 2026-10-16: 3.13.14, Windows 10 AMD64, 83 distributions, 70 env-var names). Linux CI and cloud sessions run elsewhere. When a number moves between them, the first question is "same environment?", and until now nobody could answer it with a diff.

## Procedure

1. On each machine: `python envprint.py capture --files requirements.txt tv_core > env_<machine>.json`. Values of environment variables are never written.
2. Compare: `python envprint.py diff env_pc.json env_cloud.json`.
   - **IDENTICAL**: the environment is not the cause.
   - **COMPATIBLE**: only additions; probably not the cause.
   - **DRIFTED**: read each CRITICAL line before comparing any numbers.
3. Store the capture next to a receipt (receipt-vault) so later runs can be diffed against it.

## Tool

```
python envprint.py capture [--files PATH ...] [--no-packages] > env.json
python envprint.py diff A.json B.json [--json]
python envprint.py --selftest
```
Output: `  CRITICAL package pandas version: 2.2.2 -> 2.1.0` ... `VERDICT DRIFTED`. Exit codes: 0, 1, 2.

Selftest: 7 checks (names only and no values, IDENTICAL, a CRLF-only file change stays IDENTICAL, an added package is COMPATIBLE, a changed version is DRIFTED, a python minor change is CRITICAL, an edited tracked file is DRIFTED). **Planted 1, caught 1.** Comparing only the major version failed the minor-version check.

## Limits

Native libraries (BLAS, MKL), CPU flags and OS patches are not captured. Package versions come from installed metadata, not from what was imported.

Pairs with clone-check, receipt-vault, cold-replication and windows-gotchas.

## Provenance

`skill-foundry dry run 2026-10-16: container-image-instances: PASSES ALL GATES`. Finder top hit: diff-patch, norm 0.20.
