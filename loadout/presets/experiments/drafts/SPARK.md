# Spark: six presets drawn from 44 skills (2026-12-12)

Max: "brainstorm and create the most fascinating inspiring preset ... beats the most advanced benchmark AND beats
frugal ... many different new stacks to have competitions with each other." Use the bench, the past work, and the brain.

## The prompt the session wrote for itself (and then followed)

> Beat frugal on the hardest sheet the bench has (`hard-cloud-exam.toml`: nine changes, seven house rules, 112 hidden
> checks, a rule changed in the last turn that must reach back over the earlier changes, compaction at 100k), at
> equal or lower cost. Be honest about what the brain already measured:
> reply count is the lever, not reply size (usage atlas, 2026-10-31); start text is ~6% of spend; terse output styles do
> not pay; a check that sends a session back costs 25% and 4x time (sure-quality). So no new hooks that send work back.
> Win on the one failure a hard long session has: a rule held early and lost late. Every idea goes in the session's own
> steps, run in the same reply, with notes kept OUTSIDE the repo (house rule 5: no new file). One idea per preset, so the
> tournament says which idea pays, then one preset that holds them all. Haiku first (cheap, and it fails the sheet often
> enough to tell arms apart), five runs an arm before any verdict (seriesGHM's rule 2).

## The 44 skills and what each gave

| Idea it fed | Skills (brain `skill-library/`) |
|---|---|
| **noether**: a rule is a conserved quantity, written down once, re-read, never re-derived | theoretical-physicist, mathematical-physicist, pure-mathematician, thermodynamics-engineer, writing-lean-proofs, applied-mathematician, network-scientist |
| **genome**: the smallest start that still works | minimal-genome, ablation-ladder, agent-tool-grant-minimal, architecture, sutra, token-usage-guide, token-cut-downside-ledger, settings-probe |
| **boss**: each item a level, the rule change a boss fought once | inner-child, game-design, chess-ladder, turbomachinery-engineer, combustion-engineer, team-composition-patterns |
| **darkframe**: the proving command comes before the edit | experimental-physicist, dark-frame, speed-proof, tdd-workflow, receipt-red-run-honesty, green-after-red, surgeon-scientist, ultraviolet |
| **telephoto**: far things blur, so keep them sharp through compaction | telephoto-compression, context-compression, priming-detector, anchoring-detector, orbit-or-cycle-detector, coastal-engineer |
| **the contest itself** | swiss-pairing, minimax-regret, significance-budget, cant-tell-budget, scientific-critical-thinking, hypothesis-generation, prompt-portfolio-budget, think-tank, self-improvement-loops |

## The six presets

| preset | pieces | the bet |
|---|---|---|
| spark-noether | frugal minus obsidian.inbox | rules ledger in `$TMPDIR/RULES.md`; a rule change sweeps every earlier change |
| spark-genome | deny, plugins.lean, tools.core, goal.line | the start is the cost; nothing else |
| spark-boss | frugal minus obsidian.inbox | per item: name the rules that bite, one batched check at its end |
| spark-darkframe | frugal minus obsidian.inbox | a red check before each edit, kept in `$TMPDIR/CHECKS.sh`, rerun whole on a rule change |
| spark-telephoto | frugal minus obsidian.inbox, + compact.base, compact.rejected, recall.ledger, prompts.log | code keeps the far things through compaction |
| spark-sublime | genome's start + compact.base + recall.ledger | noether + darkframe + telephoto on the smallest start |

## Tournament

Sheet `workshop/vaults/wayfinder/first-whole-preset/long-task/hard-cloud-exam.toml`, model haiku, arms bare, frugal
and the six, run by `workshop/bench/seriesGHM.py` (four series side by side, two arms each). Results: PROOF.md.
