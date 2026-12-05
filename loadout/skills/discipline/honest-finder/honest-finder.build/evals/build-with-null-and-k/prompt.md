---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Use the eight single-change results in ablation/single_changes.csv and the 200 shuffled-label runs in
ablation/shuffled_labels_runs.csv. I need the single change that most helps accuracy, how many changes were tried, and
whether the winner beats chance. Do not change the training config.
