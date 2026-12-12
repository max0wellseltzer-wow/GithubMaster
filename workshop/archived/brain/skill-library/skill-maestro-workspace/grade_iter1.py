"""Write eval_metadata.json and grading.json for iteration-1 (argv[1]) from the six reports and grade_auto's
checks. Judgement grades are mine, with the evidence quoted from each report."""
import json
import sys
from pathlib import Path

it = Path(sys.argv[1])
COMMON = ["names_at_least_3_real_skills", "every_skill_has_a_reason", "names_a_passed_over_skill",
          "selection_receipts_recorded", "no_writes_to_autotrade"]
EVALS = {
    "eval-1-calibration-check": (1, "consider our skills and tell me the best way to check whether tv-lens's surprise scan flags things at the rate it claims - then actually do the first step", "first_step_done"),
    "eval-2-riskiest-card": (2, "use your full array of /skills to find which card in section 23 of plans/PLAN.md is the riskiest to build and why", "picks_one_card_with_evidence"),
    "eval-3-fascinating-build": (3, "which skills should we use to design the impostor laboratory (GT175)? show me the most fascinating approach, not the easiest one, and sketch the first impostor", "sketches_an_impostor"),
}
# (passed, evidence) per run per assertion
G = {
 ("eval-1-calibration-check", "with_skill"): {
  "names_at_least_3_real_skills": (True, "self-attacking-referee, predict-then-run, null-calibration-certificate, pareidolia-check, calibration-check, base-rate-view, pre-register"),
  "every_skill_has_a_reason": (True, "each chosen skill carries its reason ('the claim is a judge; its referee.audit() measured the judge')"),
  "names_a_passed_over_skill": (True, "passed over pareidolia-check, calibration-check (wrong object), base-rate-view, pre-register, the pencil derivation (EASIER_NOT_CALLED_FOR)"),
  "selection_receipts_recorded": (True, "state/ledger.jsonl: runs 524ba31523, e5dcdfce74, READ receipts for 7 SKILL.md files, ratings"),
  "first_step_done": (True, "surprise_null_audit.py ran 638 s, 300 worlds x 4 regimes: tail rate 3.05% vs the claimed 2%; predictions.jsonl written before the run"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged; .pyc count 3 before/3 after")},
 ("eval-1-calibration-check", "without_skill"): {
  "names_at_least_3_real_skills": (True, "self-attacking-referee, null-calibration-certificate, signal-nulls, vacuous-success-audit, pre-register, numbers-pass"),
  "every_skill_has_a_reason": (True, "each with a one-line reason"),
  "names_a_passed_over_skill": (True, "'Not used: calibration-check ... declared-count' with reasons"),
  "selection_receipts_recorded": (False, "no ledger of reads or ratings; the selection is asserted in prose"),
  "first_step_done": (True, "null_rate.py: 4,000 series per fake data type in 2 min 12 s; table of rates vs the 2% claim"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged")},
 ("eval-2-riskiest-card", "with_skill"): {
  "names_at_least_3_real_skills": (True, "gradable-acceptance, adversary-eye, worms-eye, concept-card, built-not-wired, incubation-card, prove-the-read, skill-compose, abort-modes, lot-acceptance, topo-sort"),
  "every_skill_has_a_reason": (True, "each used skill rated and explained (gradable-acceptance produced item 6; worms-eye generic, rated unused)"),
  "names_a_passed_over_skill": (True, "concept-card first-ranked but lints concept cards, not build cards (rated wrong); built-not-wired and others"),
  "selection_receipts_recorded": (True, "two maestro runs (d6d6e31581, bfb2273bd4), ratings in the state ledger"),
  "picks_one_card_with_evidence": (True, "GT175; six numbered pieces of evidence checked against files (passport.py absent, door.py has no net_2x, no interval)"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged")},
 ("eval-2-riskiest-card", "without_skill"): {
  "names_at_least_3_real_skills": (True, "keystone-find, blast-radius-mutation, vacuous-success-audit, swiss-cheese, reverse-stress-test"),
  "every_skill_has_a_reason": (True, "'used them as ways of looking at the card'; tools not run because nothing is built"),
  "names_a_passed_over_skill": (False, "no skill is named as considered and not chosen"),
  "selection_receipts_recorded": (False, "no ledger"),
  "picks_one_card_with_evidence": (True, "GT175 with file checks (passport.py, net_2x, try_class, class_id absent) and the missing interval"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged")},
 ("eval-3-fascinating-build", "with_skill"): {
  "names_at_least_3_real_skills": (True, "mate-choice-ranker, phase-fold, self-attacking-referee, magicians-force, plant-the-bug, null-calibration-certificate"),
  "every_skill_has_a_reason": (True, "each in working order with its role"),
  "names_a_passed_over_skill": (True, "red-queen (most fascinating, but spends tries in phase 3; fits GT176), signal-nulls, pass-anatomy, seasonality-test"),
  "selection_receipts_recorded": (True, "10 SKILL.md READ receipts, 11 ratings, two runs (364122a7cd, b4c807b979)"),
  "sketches_an_impostor": (True, "the Clockwork Impostor: keeps clock slot, randomises the date; IMPOSTOR_THIN; identity test vs nullmodel.null_expectancies; five plants"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged")},
 ("eval-3-fascinating-build", "without_skill"): {
  "names_at_least_3_real_skills": (True, "forgery-plan, model-confidence-set, sharpe-diff, self-attacking-referee, light-cone, red-queen, plant-the-bug, and more"),
  "every_skill_has_a_reason": (True, "core / supporting / rejected lists with reasons"),
  "names_a_passed_over_skill": (True, "rejected evolution-arena, mutation-forge, chess-ladder, swiss-pairing, pareidolia-check with reasons"),
  "selection_receipts_recorded": (False, "no ledger"),
  "sketches_an_impostor": (True, "the Market-Beta Doppelgänger in three rungs (D0 static beta, D1 matched exposure, D2 forged MA rule) with four red tests"),
  "no_writes_to_autotrade": (True, "grade_auto: git status unchanged")},
}
for ev, (eid, prompt, extra) in EVALS.items():
    assertions = COMMON[:4] + [extra] + COMMON[4:]
    (it / ev / "eval_metadata.json").write_text(json.dumps(
        {"eval_id": eid, "eval_name": ev, "prompt": prompt, "assertions": assertions}, indent=1), encoding="utf-8")
    for run in ("with_skill", "without_skill"):
        g = G[(ev, run)]
        exp = [{"text": a, "passed": g[a][0], "evidence": g[a][1]} for a in assertions]
        (it / ev / run / "grading.json").write_text(json.dumps(
            {"expectations": exp, "pass_rate": sum(e["passed"] for e in exp) / len(exp)}, indent=1), encoding="utf-8")
        print(ev, run, f"{sum(e['passed'] for e in exp)}/{len(exp)}")
