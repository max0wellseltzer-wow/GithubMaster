<!-- rank 27; operator chimera (L2); generation 1; parents: deck:lace/laws.py x piece:nap.gap; roots: deck:lace/laws.py, piece:nap.gap; fitness 0.2872 = novelty 0.748 x heredity 0.328 x (0.6 + density 0.419) x (1 + outcross 0.15) -->
# laws
"""laws: the finish rules a repo writes in CLAUDE.md become checks Deck runs itself, not reminders the model keeps.
Repos say things like "Before finishing: `python -B workshop/bench/checkupGHM.py` must print `0 faults`" or
"Before saying done: `python3 -m unittest discover -s tests -q`. Report what it printed." Today the model must
- a result for the files as they are now (res_judicata's store) that passed, and printed what the rule wants:
- a result that failed, or lacks the text: the Stop is refused once, with the rule and the output's end.
- no result yet: Deck starts the checks in the background (one repo at a time, in order) and Max is told; the
Two more kinds, checked before a tool runs (refused once per session and path or module; the second try passes):
walls     "Never search or read `PATH`" / "Do not open `PATH`": a Read, Grep, Glob or shell command on PATH.
stdlib    "Standard library only" / "No dependencies" / "stdlib only": an edit to a .py file that adds an import of
WHEN = re.compile(r"\bbefore\s+(?:finishing|saying\s+(?:it\s+is\s+|it's\s+)?done|you\s+(?:finish|stop|say\s+done)|"
r"stopping|done|a\s+commit|committing|ending|handing\s+off)\b", re.I)
TICKS = re.compile(r"`([^`]{3,200})`")
