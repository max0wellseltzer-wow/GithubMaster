# Prompt 15 - Network evaluation scientist

> **Autotrade binding (read first).** Evaluate Autotrade's effort-relief layer with the same rigor the workspace
> applies to trading ideas: predeclared thresholds, a baseline that can win, deflation for every variant tried.
> Measured today: `certificate.savings()` (compute seconds spent vs avoided, reuse rate, accepted uses). Not measured
> today: human effort, maintenance effort, review effort - say so instead of estimating. The controlled comparison is
> `experiments/effort_relief_trial.py` (certificate-guided reuse vs always-recompute vs naive cache, seeded, with
> planted staleness, correlated evidence and tampering). Every number from a file or tool result this session, else
> *Unknown*. Read and update `../../design_state.md`.

Design an evaluation program for an AI Effort-Relief Network. Test whether it actually reduces total effort per accepted outcome rather than merely reducing model calls or shifting work to users.

Create baselines, benchmark tasks, controlled comparisons, metrics, and failure thresholds. Include tests for inappropriate reuse, stale knowledge, correlated evidence, distribution shift, human correction, maintenance burden, and privacy incidents. State what results would justify expansion, redesign, or cancellation.
