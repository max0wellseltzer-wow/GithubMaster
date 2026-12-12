---
name: cache-cli-exit-zero-handlers
description: Finds except handlers in the cache command line that may let a failed run look clean to whichever process reads its exit code. Use this whenever a session or script relies on tv-screener/screener/fast/cli.py finishing cleanly.
---

# cache-cli-exit-zero-handlers

1. Run `python -c "import ast;f='tv-screener/screener/fast/cli.py';[print(f'{f}:{h.lineno}') for h in ast.walk(ast.parse(open(f,encoding='utf-8').read())) if isinstance(h,ast.ExceptHandler) and not any(isinstance(n,ast.Raise) or (isinstance(n,ast.Return) and getattr(n.value,'value',0)!=0) or getattr(getattr(n,'func',None),'attr','')=='exit' for n in ast.walk(h))]"`.
2. Run `grep -n -i "cache" tv-harvest/progress.txt | cut -c1-160` to see whether any recorded session depended on that cache.
3. For each printed handler, trace the value main returns to its final exit.

Born from: market-fire. Parents: keys-in-process, pen-run.

Status: Read and kept by a living Claude (useful 2, fascinating 1): asks whether a failed 13,000-stock run can still exit clean by tracing handlers to the exit code; the harvest step is padding. Commands checked, status EMPTY. Not yet shown to help on a real task.
