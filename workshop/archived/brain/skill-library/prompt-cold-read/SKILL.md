---
name: prompt-cold-read
description: One cheap call that hands a prompt, brief, subagent task or handoff note to a reader with no context and returns what it would do, which words could mean two actions, and which facts are missing. Use before sending a costly or vague prompt. For a full fresh-instance acceptance test use cold-reader-round instead.
---

# prompt-cold-read

The video's test ("could a human do this from this text?") as a command. About $0.001.

1. Write the prompt to a file.
2. `python -I -B ../prompt-exam/scripts/exam.py coldread FILE`
3. Settle each ambiguous word from the session and files. Ask Max only about one that changes what you would do.

A reader with no context always lists missing facts. Those that our files answer are not faults in the prompt; put the rest in it.
