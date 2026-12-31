---
type: facts
date: 2026-12-18T19:30:18Z
generated: { by: claude-code, at: 2026-12-18T19:30:18Z }
verified:
sources:
stale_after: 
---
# A claude -p --resume call's total_cost_usd is the whole session so far, not the call

Measured 2026-12-18 (burst-control bench 3, haiku): 14 resumed calls' figures rose 0.0006, 0.0010, ... 0.0150; summed they said $0.092, the calls' tokens priced (write $1.25/M, read $0.10/M, out $5/M) gave $0.0151, the last figure $0.0150. So a bill over resumed calls is the LAST figure (or the max), never the sum. Bench 1's resumed bursts (+66-90%, rejected) were summed: priced right they tie one live session (short job 0.0029 v 0.0030; 14-message job 0.0135 v 0.0133). Fresh bursts still lose (+14% long job, +24-27% short); fresh --oneshot per message +21% on the long job. leanp's --check retry (a --resume) had the same double count, fixed with resumed_total(). Scripts: workshop/research/2026-12-18_burst-control/bench/long/.
