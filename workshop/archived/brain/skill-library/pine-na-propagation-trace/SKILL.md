---
name: pine-na-propagation-trace
description: Traces how a missing value flows through a ported Pine indicator and finds the bar at which it turns into a zero or a signal. Use this whenever the first signals appear too early.
---

# pine-na-propagation-trace

1. Feed an indicator a series with a hole in the middle.
2. Record at each step whether the output stays missing, turns zero, or recovers.
3. Run `grep -rnEi "nz\(|na\(|isnan|fillna|nan" --include=*.py tv-screener | head -40` from the repo root. It prints the port's missing-value handling and comments, to compare with how Pine treats na.
4. List the first bar after the hole where a signal could fire.

Parents: mise-en-place (list every ingredient reached for) x indicator-parity (parity run) x HONESTY-fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
