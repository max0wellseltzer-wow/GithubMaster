---
name: omori-aftershock
description: After an incident, fit the seismologists' Omori-Utsu aftershock law to the error stream that follows it - rate = background + K / (t + c)^p by maximum likelihood with the background taken from the hours before the mainshock, a likelihood-ratio test against a flat Poisson rate (SEQUENCE or NO-SEQUENCE), the hour the aftershock rate falls back to the background, and the errors expected in the next hours - from a file of timestamps or straight from a session transcript's error tool results, streamed. Use this whenever Max asks when a burst of errors will die down, whether it is safe to restart the nightly or a feed after a failure, whether errors after a bad commit are still decaying or have become the new normal, or how many more failures to expect today. Pairs with hawkes, changepoint and scheduled-run-forensics.
---
# omori-aftershock

[IMAGINED] The pitch: seismology. After a mainshock, aftershocks keep coming at a rate that falls like
1/(t + c)^p (Omori 1894, Utsu 1961), and seismologists use the fitted law to say when the region is back to its
normal background. An incident in a pipeline - a broken commit, a dead feed, a stuck lock - throws a burst of
errors and then a decaying tail of follow-on errors.

[REAL] The mechanism and the first measurements. Point-process maximum likelihood on (0, T]: log L = sum log
lambda(t_i) - mu T - K integral (t+c)^-p dt, mu fixed from a pre-incident window, K, c, p by a built-in
Nelder-Mead, compared with a flat rate by likelihood ratio (SEQUENCE needs LR >= 6 and p not stuck at a search
bound). Quiet time t* solves K/(t*+c)^p = mu. On 2026-10-16 the tool read three session transcripts' error tool
results: d7d9593f (mainshock 2026-10-12 21:00Z, 55 errors in 24 h) is a SEQUENCE with p 1.27, back to its
1.33/h background 3.5 h after the burst; e4e41a0f (2026-10-08 15:00Z) is a SEQUENCE with a slow p 0.53;
085faced (2026-10-07) is NO-SEQUENCE - its "burst" was no bigger than the rate before it. The first run over all
214 h of 085faced fitted p at its bound: an idle session's days-long gaps are not a decay, hence the default
24 h --window.

## Procedure
1. Give it the error times: a timestamp file, a JSONL with `--field`, or `--transcript SESSION.jsonl`.
2. Let it pick the mainshock (start of the busiest hour) or pass `--mainshock`; set `--pre-hours` to a quiet
   stretch before it.
3. NO-SEQUENCE: the errors are not decaying - the incident is not over or the rate simply changed (changepoint).
   SEQUENCE: read the quiet time; restarting heavy work before it means meeting the tail.
4. `--quiet-rate` sets the target when there was no background (mu = 0).

## Tool
```
python omori.py --transcript C:\Users\Max\.claude\projects\C--Users-Max\d7d9593f-....jsonl --pre-hours 6
  omori-aftershock: SEQUENCE  mainshock 2026-10-12 21:00Z  55 events in 24.0 h after it, 8 in the 6 h before
    K 7.34  c 0.301 h  p 1.27   background mu 1.33/h   LR vs flat Poisson 40.0
    aftershock rate reaches 1.33/h at +3.5 h = 2026-10-13 00:32Z  (already past)
    expected events in the next 6 h: 8.7
python omori.py errors.txt --mainshock 2026-10-16T02:00Z --window 12 --horizon 3
python omori.py --selftest       # 13 PASS lines, SELFTEST OK (simulated Omori stream: p recovered within 0.3)
```
Exit 0, 2 bad input or fewer than 8 events after the mainshock.

## Closest live skill and why this differs
Metaphor gate: BUILD; finder top hit heaps-saturation 0.18. hawkes fits a stationary self-exciting process
(every event raises the rate by an exponential kernel) and reports a branching ratio; it does not model one
mainshock with a power-law decay or forecast a return-to-background time. changepoint finds where a rate shifts.

## Proof
Selftest 13/13. Planted 9, caught 9 (integral sign flipped; p=1 log integral wrong; background term dropped from
the likelihood - first SURVIVED because it does not move the fit, only the LR, so a hand-computed log-likelihood
check was added; quiet time misses c; mu not per hour; LR test off; --window ignored; busiest hour picks the
quietest; background window leaks into the first hour). One planted mutant (dropping the per-block is_error
check) was EQUIVALENT - the line prefilter already requires is_error - and was replaced.

## Provenance
skill-foundry dry run 2026-10-16: `omori-aftershock: PASSES ALL GATES (dry run - nothing created)` (top finder hit
heaps-saturation norm 0.18). [REAL: memory nightly-capacity.md - restarts after failed nightly runs]
[IMAGINED: seismology framing]

Pairs with hawkes, changepoint, scheduled-run-forensics, transcript-grep.
