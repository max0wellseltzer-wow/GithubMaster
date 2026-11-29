---
name: harvest-source-add
description: The recipe for adding a new data source to C:\Autotrade\tv-harvest end to end - probe, peek the format, trimmed fixtures checked for the real key value, module and tests with planted bugs, sources.toml stanza, tests.json ids, dry run, real run into data\pools\NAME, push, root pointer, scheduled task, D row - as a checklist that points to the skill for each step, plus source_add.py whose --status NAME shows which steps are done with evidence (read-only), scan proves no key value sits in a fixture folder, and stanza prints the sources.toml block and missing tests.json entries. Use this whenever Max says to add, pull, harvest or schedule a new data source, API or file feed into the evidence store or data pools, someone is about to write an etf_register.py or av_register.py style script, or before reporting a new source as done. Not for tv-screener live pollers (feed-poller-add).
---

# harvest-source-add

The same recipe ran three times in one session (cd78402b, 2026-10-22 to 10-24): Kraken (L10287-10681), ETF
holdings (L10797-11257) and Alpha Vantage (L11299-11627). Each time it was rebuilt from memory with scratch
scripts (etf_peek.py, av_probe.py, av_fixtures.py, etf_register.py, av_register.py), and the registration scripts
were exactly what tests-json-registrar and record-row-append already do. This skill is the order of the steps and a
read-only status that says which are done, so a source is never reported done with one step missing.

## The checklist (each step names its skill; do not redo that skill here)
1. **Terms and ruling.** terms-reader for the provider's terms; Max's ruling recorded (step 11). Without a ruling the
   stanza stays `enabled = false`.
2. **Probe once** with api-probe: status, limits, premium refusals that come back HTTP 200 (`refusal_kind`), the
   per-second limit (`burst_probe`). Spend probes from the live job's shared daily ledger (api-probe). Keys come from
   keys-in-process (`get_value`), never typed.
3. **Peek the format** before writing the parser. ETF scars: iShares "csv" is SpreadsheetML with bare `&`; bond funds
   lead with "Name", not "Ticker"; State Street is a real .xlsx (data-intake Format scars, `sniff_body`).
4. **Trimmed fixtures** in `tests/fixtures/<source>_<WHAT>_trimmed_<date>.<ext>`, one per format variant, plus the
   refusal bodies (premium, HTML page). Then `source_add.py scan tests\fixtures --names KEY_NAME`: CLEAN or stop.
5. **Module + tests** `harvest/NAME.py`, `tests/test_NAME.py`, offline against the fixtures; refuse a web page where
   data should be (data-intake `sniff_body`). Plant a bug in the parser and see a test go red (plant-the-bug).
6. **sources.toml stanza** (`source_add.py stanza NAME` prints it): id, categories, access, limits (who shares the
   ledger), available_time, terms_url, terms_checked, enabled, max_ruling with its D number.
7. **tests.json ids** with tests-json-registrar (`python -m tv_core.testreg tests/test_NAME.py`), never a reg_*.py.
   `stanza` lists which functions are not registered yet.
8. **Dry run, then one real run** into `C:\Autotrade\data\pools\NAME` (`--dry-run` first if the module has one).
9. **Land** with land-a-change: check, commit, push master, pull live, root pointer (a clone without submodules
   needs `git update-index --cacheinfo 160000,<sha>,tv-harvest`, sha from rev-parse, never typed).
10. **Schedule** with task-register `new` (job .cmd UTF-8 without BOM, StartWhenAvailable, IgnoreNew, a time limit).
   A job that spends a daily quota: `--no-run`.
11. **D row** with record-row-append (`--skip-if-present`), numbered by decision-renumber if it collides.
12. **Verify**: `python source_add.py --status NAME --names KEY_NAME` shows every step OK. Then built-not-wired.

## The tool
```
python C:\Users\Max\.claude\skills\harvest-source-add\source_add.py --status NAME [--names ALPHAVANTAGE_API_KEY]
python source_add.py scan C:\Autotrade\tv-harvest\tests\fixtures --names A_KEY,B_KEY
python source_add.py stanza NAME
python source_add.py --selftest
```
`--status` reads only: files, sources.toml (tomllib), tests.json (a parametrized `fn[id]` counts as registered),
`git log origin/master` for the module and `git ls-tree` for the root pointer, the pool folder, the job .cmd in
`data\jobs` that runs `harvest.NAME` and its task's Last Result (`schtasks /query`), and the D rows the stanza cites
in `C:\Autotrade\DECISIONS.md`. Key values are compared in memory (api-probe `key_values_in`) and never printed.

Real runs 2026-10-24:
```
OK       key not in fixtures    7 fixture files, value of 1 key(s) not inside
OK       scheduled task         \Autotrade\harvest-alphavantage: Ready, last run 10/23/2026 9:05:00 PM, Last Result 0, next 10/24/2026 9:05:00 PM
OK       D row                  sources.toml cites D178; rows present: D178
alphavantage: 10 OK, 0 WARN, 0 MISSING
OK       D row                  sources.toml cites D159, D182, D184; rows present: D159, D182, D184
etf_holdings: 9 OK, 1 WARN, 0 MISSING          (the WARN: no --names given, ETF files need no key)
CLEAN: 21 files, 5 key value(s) compared (values never printed)     (scan of all tv-harvest fixtures)
```

## Uses and limits
- tv-harvest layout only: `harvest/NAME.py`, `tests/test_NAME.py`, `data\pools\NAME`, jobs in `C:\Autotrade\data\jobs`.
- The fixture check sees file names written literally in the test plus files starting with the name's first word;
  f-string names are not resolved.
- The D row check trusts the D numbers the stanza cites; with none cited it falls back to rows naming the source.
- English-Windows schtasks field names.

## Scars
- 2026-10-22 L10287-10681: Kraken, the first pass; the recipe existed only in the transcript.
- 2026-10-22 L10797-11257: ETF holdings. SpreadsheetML with bare `&` (L10855), "Name" header on bond funds (L11103),
  etf_register.py hand-wrote the stanza and tests.json entries, task built by hand (L11168).
- 2026-10-24 L11299-11627: Alpha Vantage. Key not visible in bash, read by winreg (L11342); NEWS_SENTIMENT and
  OVERVIEW premium refusals came back HTTP 200 (L11362); av_fixtures.py asserted the key was in no fixture (L11419);
  av_register.py rewrote the registration again; task by hand (L11493).
- 2026-10-24: the first `--status etf_holdings` called a parametrized test unregistered; fixed (`fn[id]` counts).
