---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Across pkg/ there are seven modules with two functions each. Rename every public function to a verb-first name
(load_x to read_x, save_x to write_x), update every caller and the tests, and run the tests at the end.
