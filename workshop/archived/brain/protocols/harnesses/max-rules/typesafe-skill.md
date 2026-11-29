---
name: Typesafe Skill
purpose: max-rules
when: Max installed the TypeSafe plugin (typesafe@typesafe-ai, 2026-10-20) and wants its skill used when working on…
source: C:/Autotrade/claude_components/memory/typesafe-skill.md
---
---
name: typesafe-skill
description: "Max installed the TypeSafe plugin (typesafe@typesafe-ai, 2026-10-20) and wants its skill used when working on Autotrade's AI-judgment features"
metadata:
  node_type: memory
  type: feedback
  originSessionId: cd78402b-8302-43eb-9056-23959be991f5
  modified: 2026-10-21T03:51:43.286Z
---

On 2026-10-20 Max asked for the TypeSafe skill to be installed (`claude plugin marketplace add typesafe-ai/skills`, then
`claude plugin install typesafe@typesafe-ai`, user scope) and used "when working on this project".

The skill is guidance for TypeSafe's typed-judgment models: Choice, Noul and Score primitives, confidence thresholds
validated on your own data, and docs at docs.typesafe.ai/llms.txt. It runs no commands, but any call to the API sends
the question's data to TypeSafe and needs Max's API key.

**Why:** Max's explicit request.
**How to apply:** load it whenever Autotrade work involves an AI making a judgment or classification (for example the
GT208 agent surface, label or quarantine readers, the matching of prediction-market pairs). Never send secrets or the
three-limits material to the API. Ask Max for a key before the first live call.
Related: [[autotrade-strategy-state]]
