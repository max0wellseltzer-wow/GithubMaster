"""layers: the depth model's question on a job built to be deep enough to tell its best arms apart. When it was
built, four arms had got every run of docstring_task.py fully right (high, xhigh, lean stack, quality stack; with
more runs lean is 12 of 15 and quality 14 of 15).
The job here (layers_task.py) asks in four layers, each further from the failing test: A what the seen test
shows, B the docstrings of the functions it touches, C the docstrings of functions it does not, D two rules and
one restraint the module's header states once. The ask names no layer. Same arms as depth, same repo copy, a
stack applied the way a real workspace gets it.
What is counted: unseen checks missed (46 on the day of the readings, 53 since). The names of the missed checks
carry their layer."""
KIND = "live dial (effort, and GithubMaster stacks), on a four-layer job"
DIAL = "intensity"
BET = ("Effort orders the arms on this job: xhigh misses fewer checks than high, high fewer than medium, medium "
       "fewer than low. The header's rules (layer D) are the layer most missed in every arm, and even xhigh "
       "misses at least one of them in most of its runs. No stack helps with layer D: lean, frugal and quality "
       "each miss within one check of the bare workspace.")
MEANS = ("This job did not do what it was built for: it ranks nothing, and it came out easier than the job it was "
         "meant to deepen. Low effort, which got the plainer job fully right 4 times in 15, got this one right 5 "
         "times in 5 (beyond chance, 0.016), and so did medium, high, xhigh, frugal and quality. That is a "
         "difference between two files, not between efforts. This file has a header that states its rules and says "
         "which functions need no reading, and a new function whose docstring names from_cents, the one function "
         "every miss on the plainer job was in. Neither was tested apart.")
EDGE = ("38 of 40 runs missed nothing: a ceiling, under which no arm can be seen to help. The two that did: one bare "
        "run missed the header's rule on from_cents (2 checks of layer D), one lean run left from_cents as laid and "
        "missed six checks in layers C and D. 5 runs an arm. Graded by the 46 checks of the day; every run, its "
        "edits replayed, scores the same on today's 53. The bet and the readings entered git in one commit "
        "(69c29453), so git does not show that the bet came first; three pilot sessions before the 40 (each missed "
        "nothing) are in no reading")

TASK, REPO, COUNTS = "layers_task", True, ("missed", "unseen checks missed, a job")
ARMS = {**{f"bare, {level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")},
        "bare": {}, "frugal stack": {"stack": "frugal"}, "lean stack": {"stack": "lean"}, "quality stack": {"stack": "quality"}}
URGENT, GENTLE = "bare, high effort", "bare, low effort"
