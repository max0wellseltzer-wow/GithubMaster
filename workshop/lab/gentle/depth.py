"""depth: how deep the work goes, by effort level and by GithubMaster stack. The job (docstring_task.py) is a
ledger module whose docstrings ask for more than the test a session can see; unseen checks say how much of
what was asked got done (32 on the day of the readings, 39 since). A fix that only satisfies the seen test misses
about a third of them. Every arm works in a git
repo copy made by the lab (subjects/repo.py); a stack arm has the stack applied the way a real workspace gets
it (subjects/stack.py). Asked for by Max, 2026-12-10: "how much does effort level improve the quality of our
results?" and "test for fundamentally deep quality because of systems from githubmaster and its tools".
The session is told that the module has faults and that the test shows one of them, not where the rest are.
What is counted: unseen checks missed. The cost of each arm is in its row.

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
MEANS = ("On haiku, how deep the work goes moves with effort and with the workspace. High effort got the job fully "
         "right 15 times in 15, where plain got 17 in 30 and low 4 in 15 (plain against high is called; low against "
         "plain is not, 0.11). The frugal stack at plain effort got 27 of 30 for a seventh more cost. Quality got 14 "
         "of 15 for four fifths more and lean 12 of 15 for a twentieth more, neither called against plain; high "
         "effort costs two fifths more. Which piece of the lean stack matters, if any, was not shown. On sonnet low, "
         "medium, plain and high effort each got it right, 5 runs each: the dial shows only where the job is at the "
         "edge of the model's reach.")

TASK, REPO, COUNTS = "docstring_task", True, ("missed", "unseen checks missed, a job")
COMPARES = 3        # the first bet names three stacks, each against the bare workspace: a stack is held to 1 in 60
ARMS = {**{f"bare, {level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")},
        "bare": {}, "frugal stack": {"stack": "frugal"}, "lean stack": {"stack": "lean"}, "quality stack": {"stack": "quality"},
        **{f"lean stack, without {piece}": {"stack": "lean", "without": [piece]}
           for piece in ("deny.base", "rtk.base", "plugins.lean", "herdr.verbs")}}
EDGE = ("every miss in every arm was the same two checks, on the one function no seen test touches (from_cents "
        "with a negative amount): depth here is whether the session read past the failing test. Runs not fully "
        "right, by 20,000 random deals, both ways (2026-12-11). Stacks, each held to 1 in 60: bare 13 of 30 against "
        "frugal 3 of 30, 0.008, called; against quality 1 of 15, 0.024, not called; against lean 3 of 15, 0.23, not "
        "called. Frugal's 0.008 came on a second look: the first 15 runs a side gave 0.21, and 15 more a side were "
        "added. Effort: bare against high 0 of 15, 0.004; low 11 of 15 against high, under 0.001; low against plain, "
        "0.11, and medium 5 of 15 against plain, 0.75, are not called; low against xhigh 0 of 5, 0.016. The three "
        "stacks together, 7 of 60 against bare, 0.002. Lean with one piece left out, 14 of 41 over the four arms: "
        "not told apart from lean (0.50) or from bare (0.59); and plugins.lean had nothing to switch off on this "
        "machine, so that arm is the lean stack again (with it lean is 18 of 25, 0.37 against bare). The frugal arm "
        "ran without two of that stack's pieces (obsidian is not on this machine). Timing: only bare, frugal, medium "
        "and low ran in turn with each other; lean, quality and high ran 5 the evening before and 10 just after "
        "bare (on those 10 alone: high 0.018, quality 0.11, lean 0.71); xhigh has the evening's 5 only. The first 20 "
        "runs of bare, frugal, medium and low (that evening) were replaced by a rerun and are back as two arms of "
        "their own, rebuilt from their transcripts, which do not say which of bare, medium and low a session was: "
        "frugal 5 of 5 fully right, the 15 others 11. With frugal's 5 counted, frugal against bare is between 0.001 "
        "and 0.008, whichever of the 15 were bare. Graded by "
        "the 32 checks of the day; every run, its edits replayed, scores the same on today's 39. On sonnet "
        "(`--model sonnet`, 5 runs an arm) low, medium, plain and high effort each missed nothing (19 of its 20 "
        "runs replayed on the 39: the same)")

URGENT, GENTLE = "bare, high effort", "bare, low effort"

# What `pace` may say of its ladder, and no more (2026-12-11: it showed quick under plain as if that were shown).
TOLD = ("told apart on the harder job (haiku): deep from plain and from quick, and steady from plain. Quick from "
        "plain is not (0.11), and deepest has 5 runs")

# The paces `gentleGHM.py pace` offers: its arm here, its arm in the effort model (the easy job), and how to set it.
PACES = {
    "quick": ("bare, low effort", "low effort", 'claude --settings \'{"effortLevel": "low"}\'   (or effortLevel in the project\'s .claude/settings.json)'),
    "plain": ("bare", None, "nothing to set: a bare workspace at the model's own effort"),
    "steady": ("frugal stack", None, "ghm apply <workspace> frugal   (the frugal stack, at the model's own effort)"),
    "deep": ("bare, high effort", "high effort", 'claude --settings \'{"effortLevel": "high"}\''),
    "deepest": ("bare, xhigh effort", "xhigh effort", 'claude --settings \'{"effortLevel": "xhigh"}\''),
}
