Fit every skill description in the listing. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found, so you do not re-read it:
- The run of 2026-12-31 brought every description under the cap and gave each a trigger. Its work is not in master yet:
  workshop/agents/reports/skill-tuner.md says where it is. Everything below is from before that run.
- The rows come from workshop/bench/checkupGHM.py descriptions(): globs loadout/skills/**/SKILL.md,
  .claude/skills/**/SKILL.md, apps/*plugin*/skills/**/SKILL.md and agent .md files; evals and archived are left out.
  DESC_CAP 250, DESC_BIG 500. The trigger test is DESC_EXAMPLE (use when/for/to..., when the user/you/asked..., a
  quoted phrase, a command).
- No trigger (15), the first 8: fleet/branch-integrate.collisions, fleet/premise-check.base, cost/tool-diet.cut,
  borrowed/variant-analysis.base, agent-md-refactor, health/brace-audit.base, improve-codebase-architecture,
  triangulate.
- Over 500 bytes: loadout/skills/vault/idea-card/idea-card.write/SKILL.md (501).
- hearGHM --exam at 7ee64536: tune 93/110 first (its 40 trigger phrases come from these skills), held 32/70.
