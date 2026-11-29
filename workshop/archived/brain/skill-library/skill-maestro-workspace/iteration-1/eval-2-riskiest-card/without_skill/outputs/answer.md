# The riskiest card in PLAN.md section 23 (2026-10-18)

**Answer: GT175, the impostor laboratory and the Impostor Report** (`plans/PLAN.md` lines 3079-3092).

Section 23 has exactly two cards of its own: GT175 and GT176 (§23.5). The 80 rows of the §23.4 ledger point to cards
in other sections; they are not §23 cards. GT176 comes second (see the end).

## Skills used, and how
I read each skill's SKILL.md and used it as a way of looking at the card. I did not run any of their tools, because
none of GT175's code exists yet (`tv-tests/harness/impostors.py` is MISSING), so there was nothing to run them on.

| skill | why | what it pointed at |
|---|---|---|
| keystone-find | find the node that everything else passes through | GT175 is where the passport (field 12), GT176, the door and three repos meet |
| blast-radius-mutation | rank a failure by its consequence, not by how often it happens | a wrong DISTINGUISHED is a false verdict on money research (L0); GT176 being wrong only mislabels a trait |
| vacuous-success-audit | look for a check that can never say no | the verdict rule depends on "the door's own uncertainty", and the door does not report one |
| swiss-cheese | do the gates miss the same things? | the 3 listed plants miss the biggest holes (an undefined interval, impostors that are not built) |
| reverse-stress-test (read the other way round) | start from the disaster and work back | disaster = a beta or leak strategy is stamped DISTINGUISHED and passes the CONFIRM door |

## Evidence (S3 = checked in a file this session; S1 = my inference)

1. **It has the most to lose (S3).** GT175 is class TRUST and phase 3. §23.3 says it "protects the truth of the first
   CONFIRM card". GT176 is class CRAFT and phase 6, so it only describes.
2. **Its prerequisites are not built (S3).**
   - GT161 (the passport): `tv-tests/harness/passport.py` does not exist. GT161 itself waits on GT151 and GT79.
   - GT48 (1x and 2x cost): `tv-blend/tv_blend/door.py` has no `net_2x` or `double_cost_label`. `run_once` (line 146)
     only returns `panel.run(...)` as a dict.
   - H-A (each impostor run is "one counted try"): there is no `try_class` in `tv-blend/tv_blend/canon.py` and no
     `class_id` in `tv-tests/harness/tries.py`. H-A in turn waits on GT40 and GT99.
3. **"Each already has machinery" overstates the core set (S3).** §23.2 says this, but about half of the 10 core
   impostors have no builder:
   - Market-Beta Doppelgänger: points to X031, whose existing-code column says "none" (it is GT155, not built).
   - Stale Twin: points to X047. The only code is the `is_stale` helper (`tv-lens/lens/timebase.py:31`), and the card
     behind it is GT156.
   - Reversed Oracle: ledger row I048 says "none".
   - Null Strategy: points to §18 M93. `harness/sensitivity.py` has no reversal or do-nothing function (I checked
     its 27 `def`s).
   - Clockwork Impostor ("same trade times, random signal"): `harness/nullmodel.py` keeps each trade's side and holding
     time and **randomizes the entry time**. That is the Lucky Coin. No code keeps the times and randomizes the signal.
4. **The verdict rests on a number nobody produces (S3 for the missing number, S1 for the risk).** DISTINGUISHED
   requires beating the closest impostor "by more than the door's own uncertainty". Searching door.py for
   interval or CI fields found nothing. Unless that interval is defined first, the verdict can never say no, or it
   gets made up locally. This is the vacuous-success pattern.
5. **It is a new seam across three repos and three data shapes (S3 for the shapes, S1 for the risk).**
   - Today nothing in `tv-tests/harness/*.py` imports tv-blend.
   - GT175 must join `tv_blend/causality.certify` (Expr / Registry / Series), `nullmodel.null_expectancies`
     (`list[float]` bars plus `Trade` dicts without entry times) and `door.run_once` (`Mapping[str, Sequence[Bar]]`).
   - It is also the keystone: GT176 and passport field 12 both depend on it.
6. **It may count against the candidate in a way the card does not define (S1).** The card says every impostor run
   is a counted try. With about 10 impostors x 2 cost legs per candidate, that raises K for the deflation (GT37/GT45).
   The card does not say whether these tries charge the candidate's own family, so it could penalize a strategy for
   being checked. GT37's own re-read is still open: O5, and `receipts/score_report_gt37.json` does not exist
   (PLAN.md line 91).
7. **The plants do not cover the worst failures (S1).** The three plants are: a different range, the weakest
   impostor taken as closest, and a dropped guardrail sentence. None of them covers an interval that is wrong or
   missing (point 4), or an impostor that silently falls back to a weak baseline because its builder does not exist
   (point 3).

## What would lower the risk
These are proposals, not decisions.
- Land GT48 and a door interval before GT175. Or have GT175 print INCONCLUSIVE with a named status such as
  `NO_DOOR_INTERVAL` when no interval exists.
- Ship the core set in two steps: first the impostors that really have code (Time Traveler, Lucky Coin, One-Trade
  Hero, Cost Pessimist, Search-Process). Then let the report print each missing impostor as NOT_BUILT rather than
  leave it out.
- Add plants for "interval missing but the verdict is still DISTINGUISHED" and "core impostor absent but the report
  still prints".
- Decide in the card how impostor tries are charged (to the candidate's family, or to a separate audit budget).

## Runner-up: GT176
GT176 depends on GT175 plus GT166, which in turn waits on GT140, GT141 and GT144, so its dependency chain is longer.
But it is CRAFT and phase 6, and if it goes wrong it mislabels a descriptive trait, not a verdict. It is risky to
schedule, not risky to trust.
