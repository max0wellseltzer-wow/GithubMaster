"""depth: how deep the work goes, by effort level and by GithubMaster stack. The job (docstring_task.py) is a
ledger module whose docstrings ask for more than the test a session can see; 32 unseen checks say how much of
what was asked got done. A fix that only satisfies the seen test misses 11 of them. Every arm works in a git
repo copy made by the lab (subjects/repo.py); a stack arm has the stack applied the way a real workspace gets
it (subjects/stack.py). Asked for by Max, 2026-12-10: "how much does effort level improve the quality of our
results?" and "test for fundamentally deep quality because of systems from githubmaster and its tools".
The session is told that the module has faults and that the test shows one of them, not where the rest are.
What is counted: unseen checks missed, of 32. The cost of each arm is in its row.

Second bet, written 2026-12-11 before the arms that leave one piece of the lean stack out were run: no single
piece carries the depth. With any one of lean's four pieces left out, at least 8 of 10 runs are still fully
right; what helps, if anything does, is a workspace that has settings at all, not one guard.

The first ask named the docstrings; in a pilot of one run an arm all 8 arms then missed nothing, and the ask
was changed to the one used (docstring_task.py). The first bet was written before that pilot."""
KIND = "live dial (effort, and GithubMaster stacks)"
DIAL = "intensity"
BET = ("Higher effort goes deeper: low effort misses at least twice as many unseen checks as xhigh, and xhigh "
       "misses fewer than 3. No stack changes the depth: frugal, lean and quality each miss within one check of "
       "the bare workspace, because none of their pieces reads a docstring. No arm gets every run fully right.")
MEANS = ("On haiku, how deep the work goes moves with effort and with the workspace. Low effort got the job fully "
         "right 4 times in 15, plain 17 in 30, high 15 in 15. A GithubMaster stack on a plain-effort workspace "
         "got 53 of 60 (frugal 27 of 30), for a seventh more cost where high effort costs two fifths more. No "
         "one piece of the lean stack carries it. On sonnet every effort level got it right: the dial shows only "
         "where the job is at the edge of the model's reach.")

TASK, REPO, COUNTS = "docstring_task", True, ("missed", "unseen checks missed of 32, a job")
ARMS = {**{f"bare, {level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")},
        "bare": {}, "frugal stack": {"stack": "frugal"}, "lean stack": {"stack": "lean"}, "quality stack": {"stack": "quality"},
        **{f"lean stack, without {piece}": {"stack": "lean", "without": [piece]}
           for piece in ("deny.base", "rtk.base", "plugins.lean", "herdr.verbs")}}
EDGE = ("every miss in every arm was the same two checks, on the one function no seen test touches (from_cents "
        "with a negative amount): depth here is whether the session read past the failing test. Runs not fully "
        "right, by the exact test both ways (2026-12-11): bare 13 of 30 against frugal 3 of 30, 0.008; against "
        "quality 1 of 15, 0.024; against lean 3 of 15, not called (0.23); against high effort 0 of 15, 0.004; low "
        "11 of 15 against high, under 0.001; low against medium 5 of 15, not called (0.067). The three stacks "
        "together, 7 of 60 against bare, 0.003. Lean with one piece left out, 14 of 41 over the four arms: not "
        "told apart from lean (0.50) or from bare (0.59). The arms were not all run on one day. On sonnet "
        "(`--model sonnet`, 5 runs an arm) low, medium, plain and high effort each missed nothing")
URGENT, GENTLE = "bare, high effort", "bare, low effort"

# The paces `gentleGHM.py pace` offers: its arm here, its arm in the effort model (the easy job), and how to set it.
PACES = {
    "quick": ("bare, low effort", "low effort", 'claude --settings \'{"effortLevel": "low"}\'   (or effortLevel in the project\'s .claude/settings.json)'),
    "plain": ("bare", None, "nothing to set: a bare workspace at the model's own effort"),
    "steady": ("frugal stack", None, "ghm apply <workspace> frugal   (the frugal stack, at the model's own effort)"),
    "deep": ("bare, high effort", "high effort", 'claude --settings \'{"effortLevel": "high"}\''),
    "deepest": ("bare, xhigh effort", "xhigh effort", 'claude --settings \'{"effortLevel": "xhigh"}\''),
}
