---
name: semantic-fingerprint
description: Give a cache or saved state a code key that changes only when code it USES changes - hash each top-level symbol of a module by its AST (comments, whitespace, docstrings and line numbers gone), follow the references from an entry point to every helper, constant and import it reaches, and fingerprint that closure; diff two versions to see which symbols changed and which entry keys move and why; warn DYNAMIC where getattr, globals or eval could reach names the graph cannot see. Use this whenever a cache invalidates on any edit to a file, when Max asks why every saved state was dropped after a harmless change, before keying a cache on source code, or to check which indicators a primitives edit really touches. Pairs with fast-path-proof, lru-cache, convergence-detector and speed-proof.
---
# semantic-fingerprint

## The problem (2026-10-16)
tv-screener's fast cache keys each indicator's saved state with `_code_fp` (screener/fast/cache.py:53), which hashes
ALL of prims.py. The E73 fix to `prims.Window` (a na bar resets the window) had to wait "with the next planned
prims.py change" because landing it would invalidate every saved state of every indicator (mwin.txt, deep mine C
idea 1). A docstring edit costs the same as a formula change.

## Procedure
1. List the module's symbols: `python semfp.py prims.py` (one hash per function, class, constant, import).
2. Fingerprint an entry: `python semfp.py prims.py --entry Rsi` prints the key and the closure it covers.
3. Before landing an edit: `python semfp.py --diff old.py new.py --entry Sma,Rsi,Window` - MOVED entries are the
   saved states that must be rebuilt, with the changed symbols that moved them; SAME entries keep their cache.
4. Use `fingerprint(source, [entry])["full"]` as the cache key (add a version constant for code in other modules,
   which is keyed only by its import line). Treat a DYNAMIC warning as "this key can miss a change".

## Usage
```
python semfp.py C:\Autotrade\tv-screener\screener\fast\prims.py --entry Rsi
fingerprint 6e9549afe31858ab  over 9 symbols: NAN, PYTHON_SUM_MACHINE, Rma, Rsi, Sma, Sum, SumMachine, _Smoother, isnan
python semfp.py --diff old.py new.py --entry Window
entry Window: MOVED 661826d80aca689f -> ...  because Window
python semfp.py --selftest          # 8 PASS lines
```
Exit: 0 ok (diff: no entry moved), 1 an entry fingerprint moved, 2 bad input.

## Evidence
Real run 2026-10-16 (read-only) on prims.py: 29 top-level symbols. Sma closes over 4 of them, Rsi 9, Ema 8,
TrueRange 3, Window 4 (NAN, Window, deque, isnan). The E73 Window edit would move only the indicators whose closure
contains Window, instead of every saved state. Selftest: planted 3, caught 3 (closure not followed, docstrings
hashed, line numbers hashed).

## Provenance
skill-foundry dry run 2026-10-16: "semantic-fingerprint: PASSES ALL GATES" (finder top hit merkle-tree norm 0.23).
Source: deepmine C 3.1 and direction 5 (cache.py:53, INSPIRATION_PACKET idea 4, mwin.txt).

Pairs with fast-path-proof (prove the cached path equals the slow one), lru-cache, convergence-detector (same AST
normalisation idea across skills), speed-proof.
