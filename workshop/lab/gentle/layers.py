"""layers: the depth model's question on a job deep enough to tell its best arms apart. On docstring_task.py
four arms got every run fully right (high, xhigh, lean stack, quality stack), so that job cannot rank them.
The job here (layers_task.py) asks in four layers, each further from the failing test: A what the seen test
shows, B the docstrings of the functions it touches, C the docstrings of functions it does not, D two rules and
one restraint the module's header states once. The ask names no layer. Same arms as depth, same repo copy, a
stack applied the way a real workspace gets it.
What is counted: unseen checks missed, of 46. The names of the missed checks carry their layer."""
KIND = "live dial (effort, and GithubMaster stacks), on a deeper job"
DIAL = "intensity"
BET = ("Effort orders the arms on this job: xhigh misses fewer checks than high, high fewer than medium, medium "
       "fewer than low. The header's rules (layer D) are the layer most missed in every arm, and even xhigh "
       "misses at least one of them in most of its runs. No stack helps with layer D: lean, frugal and quality "
       "each miss within one check of the bare workspace.")
MEANS = ("This job did not do what it was built for: it ranks nothing. Low effort, which got the plainer job "
         "fully right 4 times in 15, got this one right 5 times in 5, and so did medium, high, xhigh, frugal and "
         "quality. The file here states its rules once at the top; whether that header is what carried the low "
         "arms through was not tested apart (the job also differs by one function).")
EDGE = ("38 of 40 runs missed nothing. The two that did: one bare run missed the header's rule on from_cents, one "
        "lean run missed six checks in layers C and D. 5 runs an arm")

TASK, REPO, COUNTS = "layers_task", True, ("missed", "unseen checks missed of 46, a job")
ARMS = {**{f"bare, {level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")},
        "bare": {}, "frugal stack": {"stack": "frugal"}, "lean stack": {"stack": "lean"}, "quality stack": {"stack": "quality"}}
URGENT, GENTLE = "bare, high effort", "bare, low effort"
