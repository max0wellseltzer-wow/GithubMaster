---
name: alert-forge
description: Decide whether an alert rule set may ship - audit the rules TOML against the loader's allowed keys (read from its set literal with ast, nothing imported), require a positive cooldown and budget on every rule after defaults merge, require at least one test that proves a planted event FIRES and one that proves the rules stay QUIET on noise (each must assert), count each named rule's own tests, and calibrate fired alerts from a forward record (hit rate with a Wilson interval per group, UNDERPOWERED below n=50); verdict SHIP or HOLD. Use this whenever an alert type, alert rule or alerts.toml is added or changed, before turning alerts on for Max, and when Max asks whether the alerts can be trusted or how often they are right.
---
# alert-forge

## The problem
The intraday screener's alerts (tv-screener `screener/intraday/alerts.py`, D88, 2026-10-13) already have rules as data,
dedupe, cooldown, budgets and ranking, and 14 tests. The eager-cray draft's red line was different: "an alert ships
without a planted-fire and a quiet-on-noise test". The first audit (2026-10-16) found exactly that gap: 6 tests prove
an entry fires, none proves the rules stay quiet on a noise world - so a rule that fires on everything would still
pass. Calibration from the forward record was also never checked.

## Procedure
1. Run the audit with the loader (`--keys-from alerts.py`) and the alert tests.
2. HOLD on UNKNOWN_KEY / NO_COOLDOWN / NO_BUDGET: fix the TOML.
3. HOLD on NO_QUIET_NOISE or NO_PLANTED_FIRE: write the missing test (a seeded random-walk world where no layout
   should alert at more than its expected rate; a planted entry that must fire exactly once).
4. Once alerts have outcomes, pass `--record alerts.jsonl --by layout --hit hit`; quote a layout's hit rate only when it
   says CALIBRATED, never when UNDERPOWERED.

## Tool
```
python alert_forge.py C:\Autotrade\tv-screener\screener\intraday\alerts.example.toml --keys-from C:\Autotrade\tv-screener\screener\intraday\alerts.py --tests C:\Autotrade\tv-screener\tests\test_intraday_alerts.py
  NO_QUIET_NOISE   tests                    14 test(s), none proves silence on noise
  tests: 14 total, 6 planted-fire, 0 quiet-on-noise
  VERDICT HOLD (1 blocker(s))
python alert_forge.py rules.toml --keys a,b,c --tests tests --record alerts.jsonl --by layout --hit hit --min-n 50
python alert_forge.py --selftest        # 11 PASS lines
```
Exit 0 SHIP, 1 HOLD, 2 bad arguments (missing key set, bad TOML). The real run above is read-only.

## Proof
Selftest 11/11. Planted 7, caught 7 (`_work/p_alert.json`: unknown keys, zero cooldown, defaults merge, assert
requirement, UNDERPOWERED bound, boolean hits, fire check).

## Provenance
skill-foundry dry run 2026-10-16: `alert-forge: PASSES ALL GATES (dry run - nothing created)` (top finder hit
fascination-forge norm 0.43). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\skills\alert-forge\SKILL.md, plan
PG21-PG26; tv-screener alerts.py and tests]. The draft's pipeline steps (rule compiler, outbox) already exist in
tv-screener; this skill builds only the ship gate and the calibration check.

Pairs with fascination-forge (planted / null worlds), calibration-check, token-bucket and self-attacking-referee.
