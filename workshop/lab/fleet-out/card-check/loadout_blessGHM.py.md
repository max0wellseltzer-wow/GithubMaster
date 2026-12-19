I couldn't search the repo. Only Read was available, so I opened files whose paths I guessed. **I did not find a one-line card for `loadout/blessGHM.py` in any .md or .json file I opened.** Other places I checked but did not search in full are listed at the end as NOT CHECKED.

## Where the file is described

1. **`workshop/vaults/wayfinder/first-whole-preset/23-hard.md:52-60`** is the only description I found: the "Blessings (12)" section, a prose note rather than a card.
2. **`README.md:93-110`** says GHM-suffixed files are GithubMaster's own tools and lists them in a table (`ghmGHM`, `applyGHM`, `doctorGHM`, `readyGHM`, `cloudGHM`, `renameGHM`, `mergeGHM`, `usageGHM`, `mirrorGHM`, …). **`blessGHM.py` is not in that table.**
3. Other places I opened that have no entry for it:
   - `workshop/maps/PIECES.md` lists pieces only.
   - `loadout/README.md` lists programs only.
   - `CONSTITUTION.md` and `graphify-out/GRAPH_REPORT.md:1-20` don't mention it.
   - The fractal cards are kept in `graphify-out/fractal-cards.db`, not in an .md or .json file (`loadout/kits/find/fractal/fractal.base/install.py:8`).

## The 23-hard.md entry compared with the code

| Claim | Verdict | Evidence |
|---|---|---|
| "Blessings (12)" (23-hard.md:52) | Correct | `BLESSINGS` has 12 entries, `loadout/blessGHM.py:86-123` |
| ON: deny.unused, deny.skill, effort.low, rule.lean (23-hard.md:53) | Correct | blessGHM.py:86,89,92,96 |
| KEPT-ON: thinking.kept (23-hard.md:53) | Correct | blessGHM.py:100 |
| KEPT-OFF: ctx.off, bg.never, caps.kept (23-hard.md:53-54) | Correct | blessGHM.py:103,106,109 |
| HEALTH: hooks.twins, hooks.copies, gate.envsafe, meter.right (23-hard.md:54) | Correct | blessGHM.py:113,116,119,122 |
| "`python loadout/blessGHM.py` lists them" (23-hard.md:52) | Correct | blessGHM.py:176-180 |
| "`--apply` holds them" (23-hard.md:52) | **Wrong as written.** 3 of the 12 have no apply step, so `--apply` skips them: caps.kept, gate.envsafe and meter.right have `None` as their action | blessGHM.py:112,121,123,134 |
| "Each line in blessGHM.py names its receipt" (23-hard.md:54) | Correct | 4th field of each tuple, blessGHM.py:87-123 |
| "`--apply` writes `.claude/settings.json`" (23-hard.md:57) | **Incomplete.** It also writes `.claude/rules/lean.md`, copies files over `.claude/hooks/*.py`, and runs `dupes_hooks.fix`, which works on `settings.local.json` | blessGHM.py:99, 69-71, 115; docstring :14 |
| "On this branch: 7 of 12 held. Missing: the 4 ON blessings and hooks.copies" (23-hard.md:55-56) | **Probably stale.** It describes one moment in one checkout. I could not run the tool | NOT CHECKED |
| hooks.twins is missing in Max's folder because settings.local.json is local (23-hard.md:56) | Consistent with the receipt | blessGHM.py:114 |
| The command is `python loadout/blessGHM.py . --apply` (23-hard.md:59) | Correct form | blessGHM.py:173-175 |
| The entry leaves out `--selftest` and the exit code | **Missing** | blessGHM.py:5, 171-172, 181 (exit 1 if any blessing is MISSING) |

## Problems inside the file itself

- **Docstring, `loadout/blessGHM.py:10`:** it says KEPT-OFF is "applied by --apply removes it from the repo's shared settings". That is not true for caps.kept, which is a KEPT-OFF blessing with no apply step (:112).
- **deny.unused receipt, :86-87:** the receipt is "deny Artifact -10% median 5 v 5", which matches `22-cards.md:39`. But `UNUSED` (:34) does not contain `Artifact`; it lists Workflow, ListAgents, ReadNotifications and ShowOnboardingRolePicker. So the measured lever is not the one this blessing applies. The selftest even sets up `Artifact` as the repo's own deny rule (:149).
- **Receipts I matched against the 22-cards and 23-hard notes:**
  - no skills -29%, lean rule -26%, effort low -15%, no thinking +3%: `22-cards.md:28-29`
  - context management +13% / +25%: `22-cards.md:30,48`
  - caps -5% and -65% vs -72%: `22-cards.md:28,31`
  - 3,596 bytes: `22-cards.md:58`
  - effort -9 points and thinking -56% both: `23-hard.md:20-23`
  - twins: `23-hard.md:46`
- **Receipts I could not match:** "with 4 tools -77%" (:97) and "bg … -83%" (:107). I didn't find them in the lines of 22-cards.md I read. NOT CHECKED.

## Proposed card

The `README.md:96-110` table has no row for this file. Add one there:

```
| `loadout/blessGHM.py` | GithubMaster's own 12 proven defaults ("blessings": ON, KEPT-ON, KEPT-OFF, HEALTH), each with its bench receipt: lists HELD/MISSING (exit 1 if any missing); `--apply` applies the 9 that have an apply step (writes .claude/settings.json, .claude/rules/lean.md, refreshes .claude/hooks copies, removes twin hooks); `--selftest` |
```

As a one-line card with its main symbols:

`loadout/blessGHM.py — GithubMaster's 12 receipted self-defaults: report HELD/MISSING, --apply the 9 with an apply step, --selftest. Symbols: UNUSED, BLESSINGS, shared, denied, envs, drop_env, stale_copies, fresh_copies, bench_envsafe, bill_right, report, apply, selftest.`

## NOT CHECKED

- Every other .md and .json file in the repo. I couldn't search, so another entry may exist elsewhere.
- `23-every-saver-saved.md` past line 80.
- Whether `dupes_hooks.fix` touches only `settings.local.json`.
- The present HELD/MISSING state of the repo.
