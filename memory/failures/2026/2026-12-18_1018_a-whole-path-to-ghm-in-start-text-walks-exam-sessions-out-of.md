---
type: failures
date: 2026-12-18T10:18:37Z
generated: { by: claude-code, at: 2026-12-18T10:18:37Z }
verified:
sources:
stale_after: 
---
# A whole path to GHM in start text walks exam sessions out of their copy

2026-12-18: all 6 forge-max headroom rows (usage.txt 10986-10991, before ~10:30 UTC) are invalid. doctorGHM told the exam copy 'python /home/user/GithubMaster/loadout/doctorGHM.py . lists them' (the fault: default forge-max unproven). Haiku cd'd into the real GHM, did the exam there (left by_model/cold_calls in the main folder's loadout/usageGHM.py) and was graded WRONG on the untouched copy. bone-ledger's RIGHT rows ran at 08:xx, when the doctor printed nothing. Fixed in bfb5df82 (doctorGHM.tool_path names loadout/<tool> in a GHM copy). Also: an exam sheet with no base copies the WORKING TREE, so stray edits in the main folder leak into later copies; keep it clean while benching. Rule: start text must never name another checkout's whole path.
