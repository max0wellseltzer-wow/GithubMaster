---
name: pine-lookahead-on-hunt
description: Greps ported Pine scripts for request.security calls with lookahead on or gaps off and tests the effect on the HTF bar. Use this whenever a higher-timeframe value feeds a signal.
---

# pine-lookahead-on-hunt

1. Run `grep -rnE "request\.security|lookahead" tv-screener/indicators tv-screener/experiment_pynecore | head -40` from the repo root. It prints every call and its lookahead setting.
2. Run `grep -nEi "shift|lookahead|closed" tv-screener/screener/htf.py` to see how higher-timeframe values are shifted.
3. On a sample, compare the HTF value used at bar t with the HTF bar closed at t.
4. Print scripts where the used value comes from a bar not yet closed.

Parents: tolerance-edge (find where the code really flips) x call-time-collaborators (parameters that bind early) x HONESTY-grep-before-accusing

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
