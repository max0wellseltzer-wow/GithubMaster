---
name: hook-wait-ceiling
description: Adds up the hook timeouts per matcher in the archived project settings to give the longest wait one tool call can hit. Use this whenever hooks are added to a settings file without anyone summing their timeouts.
---

# hook-wait-ceiling

1. Banned skill, a settings linter that lists every hook. The cage is to read the JSON only for numbers, never to print hook commands.
2. Run `python3 -c "import json;d=json.load(open('brain/_me/archive/startup_2026-11-03/project-settings.json'));[print(e,m['matcher'] or '*',sum(h.get('timeout',0) for h in m['hooks']),'s') for e,v in d['hooks'].items() for m in v]"`.
3. Report the largest ceiling per matcher and flag any hook with no timeout key.
4. Note that blocks/tests/mutate_blocks.py applies mutants to a temporary copy, so its mutants never meet these hooks.

Born from: cagewright. Parents: settings-health, hook-preflight.

Status: Read and kept by a living Claude (useful 2, fascinating 1): sums hook timeouts per matcher into the longest wait one tool call can hit; a number nobody had computed. Commands checked, status PASS. Not yet shown to help on a real task.
