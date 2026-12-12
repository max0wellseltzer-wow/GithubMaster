---
name: verdict-header-vs-rows
description: Recounts the verdict column of the G rule-verdict addendum against its own header claim and its 42-rule total. Use this whenever a plan addendum states DELETE and KEEP counts that a person will rely on.
---

# verdict-header-vs-rows

1. Quote the claim from plans/TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_G_rule_verdicts.md, "32 DELETE / 9 KEEP-TRANSFORMED / 1 KEEP (42 rules)".
2. Run `awk -F'|' '/^\| R[0-9]+ /{n[$4]++} END{for(v in n)print n[v],v}' plans/TV_BLEND_PLAN_v3_ADDENDUM_2026-10-13_G_rule_verdicts.md | sort -rn`.
3. Keep the claim if the three counts match, restrict it if only the total matches, discard it otherwise. Grade S1 for a match, S0 for a count that cannot be rechecked. A null result is a full success.
4. Quote real_runner.py's last line, "sys.exit(99 if bad and code == 0 else int(code))", as the second claim, and note it was not run here.

Born from: crucible. Parents: plan-index-count-check, audit-claim-recount.

Status: Read and kept by a living Claude (useful 2, fascinating 1): recounts an addendum's verdict column against its own header claim; keep, restrict or discard by whether the three counts match. Commands checked, status PASS. Not yet shown to help on a real task.
