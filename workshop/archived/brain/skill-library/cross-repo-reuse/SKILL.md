---
name: cross-repo-reuse
description: List every place one Autotrade project reaches into another project's internals - imports of private _names or _modules, module._private attribute use, files loaded by path (spec_from_file_location, run_path, sys.path.insert naming another project's folder) and Class.__new__ constructor bypasses - by AST, importing nothing, then generate a consumer-side contract test that pins those names so a provider refactor fails loudly in the consumer. Use this whenever a feature reuses another repo's code, before refactoring or renaming anything in tv-core, tv-screener or tv-tests, when a cross-project import "just works" via a private name, when two projects must derive the same key (variant ids, fingerprints), and when reviewing a card that says "reuse X from Y". Companion to endosymbiosis (vendored copies) and outside-in (one module's public view).
---

# cross-repo-reuse

From session beadd1d3 (2026-10-19), building tv-blend's `ask`. It loads root tools/charge_screens.py by path,
imports the screener's private `_AND`, builds `Latest.__new__` read-only to skip a constructor that writes, and
must produce variant_id = sha256("saved-screen:" + condition), "the same key as the nightly charge". A silent
drift in any of these would double-count tries, and no test in the provider repo would notice, because the
provider does not know it has a consumer.

## Procedure

1. `scan` the workspace (or `--consumer X` for the project you are changing). Projects are the root repo plus
   every direct sub-folder with .git, check.bat, check.sh or pyproject.toml (so tv-lens and tv-forge count).
2. For each row, prefer making it public in the provider (rename, export) over pinning it. When that is not
   possible now, run `contract` and land the generated test in the CONSUMER, with PINNED filled in.
3. For BY_PATH and NEW_BYPASS rows, and any shared key, add the hand-written assertions the template lists
   (the loaded file exposes the names called; the attributes set by hand are still the ones `__init__` sets;
   the key computed through both code paths is equal).
4. Before refactoring a provider, scan with no consumer filter and read every row naming that provider.

## The tool

```
python xrepo_imports.py scan C:\Autotrade [--consumer tv-blend] [--json] [--skip DIR]
python xrepo_imports.py contract C:\Autotrade --consumer tv-blend [--file ask.py]
python xrepo_imports.py --selftest       # 13 checks
```

Pure stdlib (ast). Nothing is imported or written. Skips .git, caches, venvs, data, ideas, rescued,
SESSION_DUMPS. namedtuple's `_make/_asdict/_replace/_fields` count as public.

Selftest (2026-10-19): `[cross-repo-reuse] selftest 13/13 PASS` - a planted workspace with all four kinds, a
non-git project folder, public imports (counted, not listed), a project's own private import (not listed),
namedtuple `_make` (not listed), and a contract template that compiles.

Real-data receipt (2026-10-19, read-only scan of C:\Autotrade, 44 s):
```
BY_PATH         tv-blend -> root         tv-blend/tv_blend/ask.py:50  importlib.util.spec_from_file_location('charge_screens', ROOT / 'tools' / 'charge_screens.py')
BY_PATH         tv-blend -> tv-screener  tv-blend/tv_blend/ask.py:46  sys.path.insert(0, str(ROOT / 'tv-screener'))
NEW_BYPASS      tv-blend -> tv-screener  tv-blend/tv_blend/ask.py:64  Latest.__new__(Latest)
PRIVATE_IMPORT  tv-blend -> tv-screener  tv-blend/tv_blend/ask.py:121  screener.fast.report._AND
[cross-repo-reuse] 79 cross-project internals uses over 18 projects: BY_PATH 25, NEW_BYPASS 1, PRIVATE_ATTR 39,
PRIVATE_IMPORT 14 | by pair: root->tv-screener 40, tv-forge->tv-tests 21, root->tv-tests 4, tv-blend->tv-screener 4, ...
```
Every ask.py coupling named in the report was found. The scan also surfaced tv-forge's 21 uses of tv-tests'
private `T._data_fp` / `T._holm` / `T._nets` (forge/campaign.py, forge/lessons.py, forge/honesty.py and tests),
and nine root experiments importing `screener.screen._prepare`. The first run listed tv-screener's
`PriceBar._make` (namedtuple API); that false positive was fixed and is now a selftest.

## Uses and limits

- Static only: `getattr(mod, "_x")`, string-built imports and aliases passed through functions are missed.
- PRIVATE_ATTR is found only on names bound by an import of another project's module in the same file.
- Public cross-project imports are counted, not pinned. A public function whose signature changes still breaks
  consumers; pin the ones a feature depends on by adding them to PINNED by hand.
- The shared-key check (the variant_id rule) cannot be found by a scan; it is a line in the template to fill.
