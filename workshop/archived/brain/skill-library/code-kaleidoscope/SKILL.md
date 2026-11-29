---
name: code-kaleidoscope
description: Check code through twelve intriguing lenses at once, each a cheap exact measurement aimed at a bug class this workspace has actually suffered - names that lie (is_x returning a string, get_x deleting files), ghost citations of errata or decision ids the nearby record does not hold, silent edge clamps (the E82 bug), exists-and-write TOCTOU races, naive clocks, prose stating a different constant than the code (constsync.py extends this across files), mirror functions with no twin or round-trip test, hollow success, builtin shadows, shared mutable defaults, exact float equality and aged TODO fossils - every lens proven on a planted fault and its clean twin, plus a menu routing other questions to the library's other code lenses. Use this whenever Max asks to check, audit, inspect or look at our code in new, creative, fascinating or unusual ways, asks what is hiding in this code, before landing a big change, after a wave of new code, or when hunting another bug of a known kind. Not for proving that tests catch planted bugs (use plant-the-bug or mutation-audit), and not for metaphorical questions about a codebase's keystones and dead wood (use metaphor-questions).
---

# code-kaleidoscope

Max, 2026-10-16: *"create a skill that helps you check our code in all sorts of fascinating creatively intriguing
ways"*. A kaleidoscope turns the same pieces into new patterns; here the same code is turned under twelve lenses,
each one a cheap, exact measurement that points at a place where a REAL bug of a known kind could hide. A lens
earns its place only by catching a planted fault and staying silent on the clean twin of that fault (selftest).

## The tool

`kaleidoscope.py` - pure stdlib (ast, re, git for one lens), selftest 15/15, planted 8 / caught 8 (`plants.json`):

```
python kaleidoscope.py tv-screener/screener tv-core/tv_core            # all lenses, 15 findings per lens shown
python kaleidoscope.py PATH --lens liar,ghost,clamp --max 40           # chosen lenses
python kaleidoscope.py PATH --json                                     # every finding, for a script
python kaleidoscope.py --list                                          # the lenses, one line each
python kaleidoscope.py --selftest                                      # each lens vs its planted fault and clean twin
```

Test files are read (the twins lens needs them) but most lenses only look at non-test code. Four projects
(tv-screener, tv-core, tv-lens, tv-forge) scan in about 20 seconds.

## The lenses (each named after what it catches)

| lens | asks | the scar behind it |
|---|---|---|
| liar | does an `is_/has_/can_` function really return yes/no? does a `get_/read_/load_/check_` function write or delete? | a reader trusts the name, not the body |
| ghost | does every `E77` / `D161` a comment cites exist in the errata/DECISIONS next to it? names the sibling project when the id lives elsewhere | D70 removed on 10-15; renumbered drafts (D130 -> D165) |
| clamp | does `min(bisect_left(...), len(x) - 1)` pin an out-of-range target onto the edge element? (silent when a `x[0] <= t <= x[-1]` guard exists) | E82: 20% of real trades pinned to a stock's edge day, a false p = 0.005 |
| race | does a function ask `exists()` and then write or delete the same thing without a lock? | tv-forge E42/E43, check-then-append (TOCTOU) |
| clock | `datetime.now()` with no tz, `utcnow()`, `date.today()` | 19 time errata in six projects |
| echo | does prose say `LIMIT = 5` while the code says `LIMIT = 7`? | doc-code constants drift (11 errata) |
| twins | `load_x` without `save_x`, `encode` without `decode`; both present but no test round-trips them | round-trip tests are the cheapest strong tests |
| hollow | every return is the same success value AND exceptions are swallowed | 13 vacuous-success errata (exit 0 after doing nothing) |
| shadow | parameters or locals named `list`, `id`, `type`, `sum`, `open`... | the next use of the builtin gets the variable |
| mutable | `def f(x=[])` / `={}` / `=set()` | state shared between calls |
| floateq | `x == 0.1` in non-test code | rounding flips it silently |
| fossil | TODO / FIXME / XXX / HACK, aged with `git blame` (40 per run) | promises the code still makes |

## How to use it

1. Run all lenses on the code you are about to land or the project you are asked about. Write down beforehand
   what you expect (for example: "no clamp findings after E82").
2. Read every finding at its file:line before calling it anything. A lens is a place to look, never a verdict:
   say FALSE ALARM (and why) or REAL (and what breaks) per finding, in plain words for Max.
3. A REAL finding of a bug class gets a test first (red), then the fix, and when one instance is real, grep for its
   siblings (one flawed null meant its siblings were suspect: self-attacking-referee's null_audit_sweep).
4. A lens that cries wolf on real code gets a guard and a new planted twin in the selftest (that is how clamp
   learned the `x[0] <= t <= x[-1]` guard on its first real run).

## First real run (2026-10-16, read-only; each finding read at its line)

- liar, REAL (naming): `screener/data.py:331 read_csv_provider()` deletes a stale guessed `.toml` while "reading";
  `screener/fast/cache.py:117 has_column()` builds a column NAME (`'<id>.__has'`), it does not answer yes/no.
- ghost, REAL: `tv-forge/forge/manifest.py:20` cites D70, the row removed on 10-15. `tv-core/tv_core/environment.py:43`
  and `writer.py:4` cite E25 / E27, which live in tv-screener's (and tv-forge's) errata, not tv-core's: the citation
  should name the project.
- clamp: 0 after E82 (the two former sites are guarded); the first draft flagged them, which taught it the guard.
- hollow, FALSE ALARM: `screener/pyne_worker.py main()` reports errors per job over its pipe; returning 0 is right.
- race: 16, mostly read-then-replace caches; read each before calling one real.

## The rest of the kaleidoscope (other lenses already in the library)

| when the question is | use |
|---|---|
| which modules hold everything up, which ones nothing tests, where it bleeds silently | metaphor-questions |
| do the tests catch planted bugs? which selftests are blind? | plant-the-bug, mutation-audit |
| a function with no known right answer | metamorphic-test |
| the same helper written twice in different places | convergence-detector, exaptation-finder |
| a deleted workaround that crept back | atavism-check |
| which files always change together | linkage-map |
| how much of a file is still original; how far back it still passes | ship-of-theseus, juvenile-form |
| does a SKILL.md promise more than its tool does | peacock-tail |
| defaults bound at import (`def f(get=http_get)`) | call-time-collaborators |
| Windows-only failures in code written on Linux | windows-port-audit |
| asserts that cannot fail | weak-assert-scan |
| a luck test (null) that cries wolf | self-attacking-referee (null_audit_sweep.py) |

## Limits

Name and pattern lenses are heuristics: `liar` trusts prefixes, `race` sees one function at a time, `twins` matches
`<verb>_<rest>` names, `ghost` knows the E/D/GT formats of this workspace. Findings are leads; the fix needs a test.

Pairs with metaphor-questions, plant-the-bug, mutation-audit, metamorphic-test, self-attacking-referee and doubt-mind.

Append to C:\Users\Max\.claude\skills\code-kaleidoscope\SKILL.md (candidate #50, doc-code-constants; the `echo`
lens covers the same-file case, so this is a patch, not a new skill).
Tool: copy code-kaleidoscope__constsync.py to C:\Users\Max\.claude\skills\code-kaleidoscope\constsync.py
----------------------------------------------------------------------------------------------------------------------

## Echo across files: constsync.py (added 2026-10-16)
The `echo` lens reads comments in the constant's own file. The drift that became errata lived in OTHER files:
tv-lens E13 + tv-forge E28 + E33 (":00-:17" in three places while FORWARD_TICK_SLOT = (0, 19)), tv-forge E26
(16/12 tools vs 17/14), tv-screener E10 (RUNBOOK) and E19 (CLAUDE.md contradicting the build prompt twice),
tv-tests E19 (docstring stamp), tv-desk E1 (fee 0.26% vs the sourced 0.80%). DOC is the most words-only errata
class (14 of 19), so it needs a mechanism.
```
python constsync.py C:\Autotrade\tv-lens [--alias fee=TAKER_FEE,slot=FORWARD_TICK_SLOT] [--json]
python constsync.py --selftest      # 8 PASS lines: the (0, 19) vs :00-:17 drift, 16 vs 17 tools, fee 0.26% vs 0.008
```
It reads module-level UPPER_CASE numeric constants (and numeric tuples) from non-test .py files, then every .md /
.txt / .toml / .cfg line, .py/.sh/.ps1 comments and docstrings, and .bat `rem` lines, and compares only what the
prose STATES for the name (`NAME = 5`, `NAME is 5`, `NAME: 5`, `NAME (0, 19)`, `:00-:17 (NAME)`, `16 tools (NAME)`);
arithmetic like `NAME * (k + 1)` states nothing. Dates, E/D ids, versions and file:line refs are not numbers;
`0.8%` matches 0.008. History files (errata, progress, DECISIONS, MAX_PROMPTS, ledgers) are skipped: they state past
values on purpose. Exit 1 on any MISMATCH.
First real run (2026-10-16, nine projects): the first draft gave 149 mismatches in tv-screener alone (one-letter
names like N/T, test constants, any number on the line); after the "stated" patterns, the length floor and the
test/history skips: 0 in all nine (the FORWARD_TICK_SLOT drift was fixed on 10-09). A clean run is the baseline:
a new MISMATCH after an edit is the signal. Limit: a value that lives only in a .toml (tv-desk's fee) is not a code
constant here; unread config keys are vestigial's job.
Planted 5, caught 5 (one tuple element enough; dates counted; percent not converted; rem not read; the
parenthetical form not read).

Append to C:\Users\Max\.claude\skills\code-kaleidoscope\SKILL.md (see-also lines for the NEW layer-4 skills that
deepen four of its lenses; candidates #47, #52, #53, #54). No tool.
----------------------------------------------------------------------------------------------------------------------

## See also: deeper versions of four lenses (added 2026-10-16)
- hollow -> vacuous-success-audit: runs a CLI on empty / missing / 0-byte inputs and demands a non-zero exit or an
  honest word; also dict-truth tests, unread returncode / is_error, assert-free tests, unsized "written OK".
- race -> toctou-append-audit: read-then-append on chains outside a lock, lock files a crash leaves held, kill by
  pattern, and an N-process append test template.
- clock -> time-semantics-contract: the TIME_CONTRACT table (which instant, whose clock), ISO strings ordered as
  strings, caller-supplied record times, 30-day months and short fixture months.
- (new) hostile-caller-pass: substring ids, dict refusals as bools, self-declared "human"/"PASSED", isatty person
  doors, unchecked evidence, trusted-field echoes, replayable grants.
