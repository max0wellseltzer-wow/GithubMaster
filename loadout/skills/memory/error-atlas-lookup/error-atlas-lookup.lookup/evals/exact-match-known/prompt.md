---
tags: [memory]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I got this error when I ran the loader. Has this repo fixed it before? Check first, then tell me what to try.

Traceback (most recent call last):
  File "app/load.py", line 3, in <module>
    import yaml
ModuleNotFoundError: No module named 'yaml'
