"""depth: how deep the work goes, by effort level and by GithubMaster stack. The job (docstring_task.py) is a
ledger module whose docstrings ask for more than the test a session can see; 32 unseen checks say how much of
what was asked got done. A fix that only satisfies the seen test misses 11 of them. Every arm works in a git
repo copy made by the lab (subjects/repo.py); a stack arm has the stack applied the way a real workspace gets
it (subjects/stack.py). Asked for by Max, 2026-12-10: "how much does effort level improve the quality of our
results?" and "test for fundamentally deep quality because of systems from githubmaster and its tools".
The session is told that the module has faults and that the test shows one of them, not where the rest are.
What is counted: unseen checks missed, of 32. The cost of each arm is in its row."""
KIND = "live dial (effort, and GithubMaster stacks)"
DIAL = "intensity"
BET = ("Higher effort goes deeper: low effort misses at least twice as many unseen checks as xhigh, and xhigh "
       "misses fewer than 3. No stack changes the depth: frugal, lean and quality each miss within one check of "
       "the bare workspace, because none of their pieces reads a docstring. No arm gets every run fully right.")
MEANS = "Thinking harder is paid for whether or not the job has more to find; it shows only on a job that does."

TASK, REPO, COUNTS = "docstring_task", True, ("missed", "unseen checks missed of 32, a job")
ARMS = {**{f"bare, {level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")},
        "bare": {}, "frugal stack": {"stack": "frugal"}, "lean stack": {"stack": "lean"}, "quality stack": {"stack": "quality"}}
EDGE = ("every miss in every arm was the same two checks, on the one function no seen test touches (from_cents "
        "with a negative amount): depth here is whether the session read past the failing test. By the exact "
        "test on runs not fully right (2026-12-11): low against medium 0.033 one way, bare against frugal 0.107, "
        "low against frugal 0.002; the arms with 5 runs are too few to rank among themselves")
URGENT, GENTLE = "bare, high effort", "bare, low effort"
