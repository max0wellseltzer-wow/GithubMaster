# Known facts about our setup (do not report these as new)
Claude Code on Windows, one PC, 3.9 GB RAM, Opus at high effort, a subscription plan with a weekly limit, several sessions at once.
Our bill, measured on 11,049 replies: cache writes about half, output about a fifth, cache reads the rest. Weights: read 0.1, 1 h write 2, output 5.
Already done: skills moved out of the listing into a library found on demand (listing about 1k tokens); CLAUDE.md files short; effort plugin
removed; 1 h cache kept; shell output capped by a mod with the full text saved to a file; pytest quiet; PowerShell tool off; MCP servers mostly off;
tool definitions deferred through ToolSearch; deny rules for caches and virtualenvs; handoff notes and /clear between topics; a usage meter.
Max has ruled: no cheaper model for subagents; no sending code to other vendors' models; no terse "caveman" output; Artifact tool stays;
he likes long conversations; auto-compact is off on the PC by his choice.
Backtested on our data: cutting all Bash output 60-90% saves 1-6%; cutting every tool result 94.6% saves 12-14%.
Useful to us: anything measured, anything about what enters the context and how long it stays, subagent start size, cache behaviour,
prompt patterns that get the right answer in fewer replies, and arguments that a popular tip is wrong.
