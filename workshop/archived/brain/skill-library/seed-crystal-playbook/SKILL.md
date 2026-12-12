---
name: seed-crystal-playbook
description: Grow one template play into a whole pre-registered family in one shot - every combination of its parameter axes becomes a variant with a stable id and spec hash, the family size (plus trials already burnt) is stamped into a Bonferroni bar and the expected best noise z, and a family hash seals it - then judge results only against that stamped bar, refusing a result for a variant that is not in the family, refusing an edited family, and listing variants nobody reported. Use this whenever Max is about to try "a few versions" of a play, sweeps lookbacks or exits, asks "how many variants did we really try", wants a pre-registration for a parameter grid, or a best-of-N result is about to be quoted at the single-test bar. Pairs with pre-register, playbook-from-results and deflated-sharpe.
---
# seed-crystal-playbook

Catalogue name: seed-crystal-playbook (#36, CROSS_POLLINATION #35, playbook-from-results x pre-register). A seed
crystal makes a supersaturated solution grow many copies of one lattice; here one template grows a family whose
size cannot be forgotten.

## The problem
Variants get tried one at a time - a 20-day lookback, then 50, then an ATR exit - and each is pre-registered alone
at alpha 0.05. The family size is never written down, so the multiplicity is hidden; the finders-discipline rule
(memory, "report selection cost") exists because of this. pre-register freezes ONE hypothesis and its code;
playbook-from-results ranks plays by edge x tradability / cost; deflated-sharpe deflates a Sharpe given a trial
count you must supply. None of them makes the family the unit of registration, so none can refuse a variant
smuggled in later or notice a variant silently dropped. CATALOG_JUDGED row 36: "A template that emits a family of
pre-registered variants with the family size built into the deflation ... removes hidden multiplicity".

## Procedure
1. Write the template: play name, the fixed `base` parameters, the `axes` to sweep, `alpha`, and `prior_trials`
   (variants of this play already looked at before today - they count).
2. `grow` once. The family file is the pre-registration: commit or hash it with pre-register BEFORE any variant
   runs. grow refuses to overwrite an existing family file.
3. Run every variant. Write `{variant_id: z}` for all of them, including the boring ones.
4. `judge`: each variant is held to the stamped bar (alpha / N, two-sided). A result for an id not in the family is
   REFUSED (a smuggled variant); a missing id is UNREPORTED and the exit is 1 - a dropped variant is a hidden
   trial. Quote the expected best noise z beside the winner: a winner near it is what N noise variants produce.

## Tool
```
python seed_crystal.py grow trend_template.json --out trend_family.json
  seed-crystal: trend family of 6 (6 variants + 0 prior trials)
    alpha 0.05 -> each variant must clear p < 0.00833, |z| >= 2.638
    best |z| expected from 6 pure-noise variants: 1.300
    family hash 5731502729e588c2...
python seed_crystal.py judge trend_family.json results.json
python seed_crystal.py --selftest     # 17 PASS lines, SELFTEST OK
```
Template used above: `{"play": "trend", "base": {"asset": "BTC"}, "axes": {"lookback": [20, 50, 100], "exit":
["20d", "atr"]}, "alpha": 0.05}`. Ids are independent of axis order. Refuses empty axes, a repeated axis value,
an axis shadowing a base key, N above `--max-n`.

## Proof
Selftest 17/17. Planted 10, caught 10 (prior trials dropped from N, Bonferroni removed, one-sided bar, axis order
leaking into ids, duplicate-value refusal removed, smuggled-variant refusal removed, UNREPORTED dropped, family
hash check removed, judged at 1.96 instead of the stamped bar, base-shadow refusal removed).

## Provenance
skill-foundry dry run 2026-10-16: `seed-crystal-playbook: PASSES ALL GATES (dry run - nothing created)` (top
finder hit playbook-from-results norm 0.19). [REAL: unbuilt/CATALOG_JUDGED.md row 36; CROSS_POLLINATION #35]

Pairs with pre-register (commit the family file), playbook-from-results (where the template play comes from),
deflated-sharpe, fdr-control, mate-choice-ranker.
