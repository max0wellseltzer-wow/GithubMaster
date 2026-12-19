---
type: drafts
date: 2026-12-18T19:58:22Z
generated: { by: claude-code, at: 2026-12-18T19:58:22Z }
verified:
sources:
stale_after: 
replaces: memory/drafts/2026/2026-12-18_1857_lawbook-seed-fits-from-usage-txt-unbought-0-tokens.md
---
# Lawbook laws, refit without the 2026-11-25 outage

2026-12-18. Supersedes the seed-fit note. workshop/bench/lawGHM.py (ghm law) fits laws on usage.txt halves and keeps them in workshop/bench/laws.txt. DATA: 2026-11-25 logged 1,031 api_error runs as WRONG 1-turn runs; lawGHM and model_route now drop them (forecastGHM already did); armsGHM.load still returns them. LAWS (held-out skill): cost~turns live for every model (haiku slope 1.13, +0.80; sonnet 0.76 pooled but ~1.3 within arms: pooling arms flattens it). Pooled P(right)~turns RETIRED (its +0.04 was the outage). By model: haiku's right-rate peaks at 3-7 turns (87%) and falls to 55% past 34 (pright~turns[haiku], holds in 89% of arms); sonnet flat. Per-turn cache reads are flat (start load dominates). ROUTING (model_route --escalate, 8 shared sheets): haiku-then-sonnet-on-WRONG 88.3% right at $0.145 beats always-sonnet 86.8% at $0.180. APPLIED: timebox.turns nudges haiku sessions at 10 tool calls, others at 20 (not in any stack yet).
