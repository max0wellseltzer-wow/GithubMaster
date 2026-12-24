# The thinker (a faculty)
Sees what others don't, and keeps looking after the obvious answers run out. Two parts, each a skill with its own program and tests:
- `remainder/`: hunting in rounds kept in a file, each round told what is already found, stopped by code, judged by a separate Claude with planted lies.
- `dream/`: the hives that won against plain asking (Impossible Object, seeds, Floor, Other Worlds) and the tools for a blind stranger's pick.
- `checks/`: three small programs that keep the thinker honest about its own results (luck, sealed guesses, an exam a judge can fail), with their known flaws.
Calls, scores and the five tests are in faculty.json; how each hive was scored is in SCORES.md. Ships off. Its memory lives in the project it works on.
Check it: `python3 remainder/remainder.base/test_remainder.py`, `python3 dream/dream.base/hive.py selftest` and each `python3 checks/X.py --selftest`.
