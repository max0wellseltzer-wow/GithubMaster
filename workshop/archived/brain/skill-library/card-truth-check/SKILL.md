---
name: card-truth-check
description: Run a plan's build card (a `### GTnnn:` section of C:\Autotrade\plans\PLAN.md, or any plan in that form) against TODAY's code before it is built or before the card text lands - every `path:line` cite must still exist and still hold the name quoted next to it (CITE_DRIFT says where it moved), files the card calls new must not exist yet, named red tests are checked for existence (and with --run-red actually run, RED_ALREADY_GREEN if one passes), and every planted bug in the card's tests/plants/gt<nnn>*.json must have its `old` text exactly once, byte for byte as tools/plant.py needs (PLANT_MISSING / AMBIGUOUS / CRLF / NOOP / NOFILE). One verdict per card - BUILT, EXECUTABLE, STALE or BLOCKED. Use this whenever a card is written, rewritten or amended, before starting to build a card, before telling Max a plan is executable or when he asks "is the plan 100% ready", before calling a card's rule lost (grep later cards first), after a refactor that may have moved cited code, when a plant goes MISSING, and first in a cold-reader round. Companion to gradable-acceptance and plan-closure.
---

# card-truth-check

From the 2026-10-17..19 plan sessions (skill-mine report, candidate #1). Cold-reader round 5B found "9 of 11 cards
GT41-GT123 not executable" ("GT41: no env subcommand; plant cannot be killed", "GT75: the exclusive default breaks
test_asof.py:140", "GT123: wrong repo; grep is not red"); a bird's-eye pass then corrected "Fourteen stale facts"
(fills.py:33, sensitivity.py:378 ...) and about 15 cards asked for things already in code. While building, the GT151
plant went MISSING after `variants` was added. Five rewrite agents had been briefed by hand with the same rules:
"every code claim cites file:line and is true today; red tests fail today; each plant is caught by a named test".
Max: "The only Plan I will aprove is The one we can immediatly execute in another instance". This tool does the
mechanical half of that briefing, so readers (cold-reader-round) spend their effort on meaning.

## Procedure

1. Before landing or amending a card: `python cardcheck.py GTnnn`. Fix every CITE_GONE / CITE_TEXT_GONE (the code
   moved or was renamed: re-read it and rewrite the sentence), every CITE_DRIFT (update the line number to one of
   the `now at` lines), and every NEW_EXISTS on an unbuilt card (the thing exists: reuse it, or say "extend").
2. Before building a card: run it again (plans go stale between writing and building), then `--run-red` once the
   red tests are written: a red test that passes before the change is not red.
3. After building: the card should read BUILT with every plant PLANT_OK.
   - A `\n` case in a CRLF checkout is PLANT_OK with `crlf: true`: since 2026-10-20 tools/plant.py matches it with
     the file's own line ending (before that, 55 of tv-blend's cases were MISSING on this PC and never ran).
   - PLANT_CRLF is now only the reverse: a case written with `\r\n` against an LF file.
4. Periodically: `--all` for the whole plan and `--plants <repo>/tests/plants` per repo (plants rot as code moves).
5. Before saying a card's field or rule was LOST (dropped by a rewrite, never built), grep the LATER cards for its
   key words and its id: `grep -n "GT117\|adjusted" plans/PLAN.md`. A later card often took the work over on purpose
   ("the full card of GTnn", "supersedes", "takes over"). Only a rule that no later card and no code holds is lost.
   On 2026-10-20 (L887-L1303) GT117's price-adjustment rule was reported lost and a new card proposed; GT118 had
   taken it over and was already built, and the claim had to be corrected in the plan.
6. "Is the plan 100% ready?" (Max, L1305): answer with `--all` verdict counts (BUILT / EXECUTABLE / STALE / BLOCKED),
   card_audit's INCONSISTENCIES line, and which cards wait on Max. Do not say 100% unless STALE and BLOCKED are 0
   and a cold reader has walked the first cards; say what is left otherwise.

## The tool

```
python cardcheck.py GT39 GT42                       # verdict line + every non-OK finding per card
python cardcheck.py --all                           # every '### GTnnn:' / '### H-x:' card in plans/PLAN.md
python cardcheck.py GT42 --plan other_plan.md --root C:/Autotrade --window 8 --json
python cardcheck.py GT42 --run-red                  # also run each existing red test with pytest (targeted only)
python cardcheck.py --plants C:/Autotrade/tv-blend/tests/plants
python cardcheck.py --selftest                      # 11 checks (12 when pytest is installed)
```

Pure stdlib, read-only (it never writes, never imports project code; `--run-red` runs single tests with
PYTHONDONTWRITEBYTECODE=1). Exit 1 when a card is BLOCKED, STALE, broken-BUILT or missing, or a plant is bad.
Repo resolution: the card's `- repo:` / `- repo/branch:` line (aliases harness=tv-tests, blend, harvest...), path
prefixes (`tv_blend/` -> tv-blend, `harness/` -> tv-tests, `screener/` -> tv-screener ...), a repo named in the path
(`tv-lens/...`), `.claude/skills/...` (project, then user), bare basenames (`us_stocks.py:60`, unique match in the
card's repos or plans/), then every repo. Plant `file` paths are resolved against the plant's repo, the card's
repos, then the root (plant.py's `--cwd` varies).

## Receipt (real run, 2026-10-19, read-only)

```
GT39: BUILT - cites 0 (ok 0, drift 0, gone 0); new 1 (exist 1); red 1 (present 1); plants 4 json (ok 4)
GT42: EXECUTABLE - cites 1 (ok 1, drift 0, gone 0); new 3 (exist 0); red 5 (present 0); plants: 4 in prose, no json
GT128: STALE - cites 3 (ok 2, drift 1, gone 0); new 2 (exist 0); red 0 (present 0); plants: 2 in prose, no json
  CITE_DRIFT harness/panel.py:309 quoted 'rotation_p' now at [325, 541, 551, 629]
GT179: BUILT (but plants or cites broken) - ... red 21 (present 21); plants 16 json (ok 15)
  PLANT_MISSING tv-forward/gt179.json#1 config/forward_gemini.toml
--all: CARDS BUILT 26, EXECUTABLE 122, STALE 1   (149 cards, 47 cites, about 20 s)
--plants tv-blend: PLANTS 450 cases in 41 files: ok 379, bad 71   (55 PLANT_CRLF, 15 PLANT_MISSING, 1 AMBIGUOUS)
```

Checked by hand: GT179's tv-forward plant expects a 2-config `screener_configs` list, the file now has 3 (a stale
plant); tv-blend `p9_cli.json#1` ("children of an unknown operator") no longer occurs in `tv_blend/__main__.py`;
tv-blend's working tree is CRLF (`git ls-files --eol`: i/lf w/crlf, core.autocrlf=true), which is what the 55
PLANT_CRLF are. GT42's one cite (`tv_blend/ratios_fit.py:472` next to `constant_audit`) holds. Other repos' plants:
tv-core 14/14, tv-screener 21/21, tv-tests 52/52, tv-lens 5/5, plans 27/27, tv-forward 2/3.

## Uses and limits

- Quoted-text matching is a heuristic: it takes text inside the cite's own backticks (`x.py:56 CHART`) or a
  backticked token right beside it (only spaces, brackets or at/in/see between). A cite in a comma list with no
  adjacent token is only checked for line existence (CITE_LINE_OK). It searches +-8 lines (`--window`).
- "new" means `new `x.py`` or `` `x.py` (new) `` / `(new, ...)` / `(new; ...)`; `(new subcommand ...)` is read as an
  addition to an existing file. Runtime files a card says it creates (chains, logs) show as NEW_ABSENT, harmlessly.
- BUILT = every named red test is defined under the repo's tests/ (or, with no test names, its plant json and every
  new file exist). It does not prove the tests pass; `--run-red` and the project's check do that.
- It does not judge meaning (contradictions, a plant no test can catch, a contract other cards break): that is
  cold-reader-round's job, and equivalence-probe's for plants.
- §26-style outcome+tests cards cite few lines on purpose, so most of their checking is red tests, new files and plants.
