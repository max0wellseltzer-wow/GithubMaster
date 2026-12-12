# Prompt 07 - Network experimentation (skeptical research team)

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). The workspace already practises
> what this prompt asks: pre-registration (`tv_core.decision`), deflation by every try ever run (`harness.tries`),
> null models (`harness.nullmodel`), sequential tests (`harness.sequential`). Use the same discipline on the
> effort-relief layer itself. The pilot is Autotrade's own research loop (certificates for screener/backtest/gate
> results, the forward record, the Tries Log); the decisive experiment is a seeded randomized trial of
> certificate-guided reuse vs always-recompute vs naive cache (`experiments/effort_relief_trial.py`), with its kill
> criterion written BEFORE it runs. Every number from a file or tool result this session, else *Unknown*. Read and
> update `../../design_state.md`.

Act as a skeptical research team designing experiments for an AI Effort-Relief Network: a customizable network that helps people and software reuse work safely and coordinate toward accepted outcomes.

First challenge whether a network is needed at all. Compare it with a simple script, shared database, workflow tool, human process change, and no intervention.

Then propose a narrow pilot and a rigorous evaluation. Measure total cost per accepted outcome, including compute, time, human attention, corrections, maintenance, and recovery. Test appropriate reuse against fresh recomputation; include stale information, correlated evidence, privacy boundaries, malicious inputs, and dependency changes.

State hypotheses, baselines, metrics, confounders, failure thresholds, and kill criteria before proposing a large-scale build. End with the smallest experiment that could decisively show whether the network is worth pursuing.
