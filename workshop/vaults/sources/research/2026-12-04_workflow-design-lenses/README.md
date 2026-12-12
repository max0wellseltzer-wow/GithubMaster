# Research, 2026-12-04: lenses for designing workflows (for `githubmaster`)

Question: what should the workflow that designs workflows (`.claude/workflows/githubmaster.js`) know, check and
try, from (1) the science of agentic workflows, (2) fields outside AI, and (3) this repo's own runs? Three research
agents, one synthesis. Sourcing honesty: note 1 fetched only the arXiv abstracts for MAST, ADAS, AFlow, MaAS and DGM;
its other figures, Anthropic's posts included, are from memory and tagged `[U]`. Note 2 is from established sources,
not re-checked on the web. Note 3 cites file:line or commit hashes; a few line numbers may be off by one or two.

| file | what it is |
|---|---|
| `notes/1_agentic_workflow_science.md` | automated workflow design (ADAS, AFlow, MaAS, DSPy, DGM), MAST failure taxonomy, Anthropic patterns, judge biases, durable execution; 6 design rules per section |
| `notes/2_strategies_viewpoints_philosophies.md` | 33 strategies (Toyota to Goodhart), 11 viewpoints with 3 questions each, 7 philosophies, the top 12 ranked |
| `notes/3_repo_lessons.md` | cost measurements, live-run failures, verification lessons, Max's preferences, unbuilt ideas |

## What was built from it

| lens | built as |
|---|---|
| chaos engineering (Netflix) | `flowGHM.py check`: the dry run again once per agent with that agent dead; a TypeError is a WARN; the selftest holds every saved workflow to it |
| positional resume (repo) | `flowGHM.py check`: a resume probe says at which agent `args.notes` first enters |
| subagent sees only its prompt; commander's intent | `flowGHM.py check`: a prompt that points outside itself ("the above") is a WARN; Distill asks for intent and a falsifier |
| wisdom-of-crowds independence | `flowGHM.py check`: 3+ identical prompts is a WARN; designer lenses are a deck of 7, never clones |
| the >25 agents /usage warning (repo TODO) | `flowGHM.py check`: WARN over 25 agents; a rough cost line on every check |
| judge position/label bias | Judge sees the designs lettered, angles hidden |
| pre-mortem (Klein) + 11 viewpoints | Judge returns both with the plan, at no extra agent |
| andon cord, via negativa, canary | every stage names its BLOCKED return; every design names the stage it cut and its canary args |
| mood board (the video's references folder) | `args.refs`; `args.improve` redesigns a saved workflow under a new name |
| budget holder | with a budget, githubmaster stops at the plan when under ~450k remain |

Left, and why: a held-out eval set of 20+ cases before accepting a redesign (note 1, rule 1) and an archive of
failed candidates (AFlow/ADAS) need live runs to fill; seeded-defect tests for verifiers (mutation testing) belong
in each designed workflow's fixture, not in the designer. Both wait for the first live runs.
