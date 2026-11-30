# The one setup we keep (DRAFT, 2026-11-02, session 47a653fe; not settled until Max says)
Max: "lets find a good balance between useful and frugal so we can finally keep one permanent". D202 decides the balance: spend on what can catch a wrong result or lost task; cut only what a measurement shows changes nothing; never cut a check to save money; memory is a cost too. Numbers audited by numbers-auditor 11-02, then corrected.

| Part | We keep | Evidence | Reopen only if |
|---|---|---|---|
| Model | Sonnet for main and helpers (D199); Opus when Max picks it; Fable when he names it | Sonnet medium 10/10 real tasks at $0.174 a task; Opus medium 6 of 9 at $0.672 on its passes, its 3 failures logged at a false $0, so the prices are not like for like | Sonnet starts losing real work |
| Effort | Medium. Low is allowed by hand where a test will catch a miss | Low -14.5% and 9/9, but one trial; one task, exec_stale_halt, varied $0.10-$0.19 by machine | Max asks |
| Rule files | Keep all three CLAUDE.md layers | Without them -9.1% cost, +16% time; the rules were not what was tested | A rule is shown unused and Max agrees |
| Settings | The thin set in `.claude/settings.json`; unused plugins off | Thin with rules $1.59 against default $1.82, confounded; no skill call from those plugins in the 14-day and 7-day counts (helper use only checked for the top 60 names) | A switched-off thing is needed |
| Checks | numbers-auditor on reports with numbers; edge-adversary on any good result; tests before commit. A check counts only if it is shown to fire | 12 verifier runs $16.3, each found a defect, and this draft's own audit found 7 things to fix. Run 3 carded GT517 (the nightly bus logs only successes) and put REG:MT21 (which brakes bite) on HOLD | Never to save money |
| Long chats | Hand off near 180k, before 300k | 21.5% of asks past 300k took 44.6% of main-chat spend; $0.202 a reply against $0.076 at 50-100k (`tools/work_ledger.py`; bigger jobs also sit there) | Max changes the cue |
| Where to work | Long jobs in the terminal with the mod; one interactive session | First request 8.6k-18k in the terminal, 33k-44k on desktop (16 transcripts, not a controlled test) | The desktop start shrinks |
| Helpers | lean-worker unless the job needs web or nested agents; count agents x replies before a fan-out; spot-check what comes back (line count, distinct reasons) | Median a run $0.24 against general-purpose $2.28, not controlled; 4+ helpers drew "keep going" 10.0% against 3.8% (p 0.05); Run 3 told this session 2 of its 6 first-pass judge groups returned bulk reasons and were redone (its report, no file) | A job needs more |
| Open sessions | Archive when done; inactive ones after 1 day (Max sets it) | 2.1 GB in Claude on a 3.9 GB PC | More memory |

## What stops
The token study. It cost about $177 by hand class and returned $6-11 in measured savings, Sonnet subagents aside (unaudited). No new paid token experiments unless Max asks; Anthropic covers model and effort far better than we can. Reading logs we already have stays allowed, because it costs almost nothing: the dated rows 16, 37, 38, `tools/work_ledger.py`, and Run 3's zero-cost rechecks (helper break-even against the measured Sonnet reply; whether a skill's `model:` line switches anything).

Locking this drops, each to be marked 🛑 in `2026-11-01_remaining.md`: queue4's replication and config arms (rows 23, 24), R1, R3, R4 (rows 43, 45, 46), R5's trim port (row 47) and Run 2 (row 58). Row 21's helper-summary test also needs Max's answer, since it is the largest open lead, modelled at $280-347 in 14 days. The EVO runs on real data (GT514, GT515) are not token work and stay.

## What the ledger did not show
"Keep going" nudges were 7.1% past 180k against 3.1% under it (27/381 and 23/747, p 0.0033), but without the 3 most-nudged sessions it is p 0.30. Plan asks drew them 13.6% against 4.1% (p 0.011), and long briefs fewer than short asks (2.2% against 7.0%, p 0.0125). All observational, the smallest p-values from 8 tables of cuts, picked after looking, and nudges are 50 of 1,128 asks. Leads only.
