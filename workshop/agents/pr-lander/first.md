Land the PR backlog. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found (2026-12-29), so you do not re-read it:
- 29 open PRs, opened 12-24 to 12-28, none carded. The last 97 merged PRs took a median 2.1 h to merge, so these 29
  are the stuck tail, not normal flow.
- GitHub calls 4 dirty (conflicting): #638 (push-to-main guard, PowerShell), #587 (route.hands, 38 jobs by code, +5,121;
  ASKED.md says "merge it or close it"), #579 (blind.py, where Claude breaks II, draft), #534 (bench rows, paid runs,
  draft, 188 files: union the rows, never drop a paid row; #640 "keep the paid rows only drafts 534 and 579 hold"
  overlaps it).
- Not draft and mostly green, with "unstable" usually meaning only cancelled macOS runners: #651, #648, #646 (the only
  clean non-draft), #642, #641, #640, #638, #635, #631, #587, #580, #566 (+1,905 over 154 files), #544, #542.
- Drafts: #653 (Linux checks FAILED), #652, #650, #649, #647, #645, #643, #637, #636, #629 (+6,274, includes #584), #584,
  #579, #567, #534, #528.
- Likely folds to check: #629 contains #584; #653 is round two of #649 (the core); #640 against #534 and #579; #652
  and #648 both wake pieces at their moment (compare their touched files).
- Max's rule: "a draft he has not approved ... will not get in the way or be implemented into anything until I say so".
  Cards recommend. They never merge, close or mark ready.
- Master's own verify at 7ee64536 failed only `speed` (doctorGHM's selftest at 4.0x budget, measured under load):
  run it alone before blaming a PR.
- This branch (claude/agent-architect) is one more PR: card it like the others.

Begin with `python -B loadout/fleetGHM.py census max0wellseltzer-wow/GithubMaster`.
