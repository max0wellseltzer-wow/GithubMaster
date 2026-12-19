<!-- rank 15; operator inversion (L2); generation 1; parents: deck:sessions/replies.py; roots: deck:sessions/replies.py; fitness 0.3254 = novelty 0.499 x heredity 0.599 x (0.6 + density 0.489) x (1 + outcross 0.0) -->
# repliplies
"""Preventable replies: the text Max had to type because a session got something wrong, forgot, or asked.
Pure code, no model. Patterns are copied from GithubMaster (workshop/archived/.../lean-study/pipeline/goal_71.py
CORR, checked by hand at 12 of 15 true; goal_80.py claim corrections; restart_tests.py rejections;
CORR = re.compile(r"\b(i told you|i said|i already|that'?s not|that is not|not what i|you didn'?t|you did not|you forgot|"
correction", thumbs) calibrate the detector: precision per kind starts from the hand check (12/15) and moves.
The first message of a task is the task itself, never preventable. Max's own labels (deck window: "not a
mood      frustration with no other sign                                    -> every dial a little
redo      Max asks again for what he asked in this task                     -> check, escalation
repeat    Max says again what he said before a rebirth or in another session -> handoff, rebirth_at, card_cap
correct   Max corrects work                                                -> model, effort, check
claim     Max corrects a wrong claim                                       -> model, effort
clarify   Max answers a question the session asked in its first turns      -> handoff, opener, ask_first
setting (a repeat after a rebirth is the handoff's fault, not the model's):
Each reply gets a kind and a cause: the dial that most likely made it happen, so the blame lands on the right
loadout/kits/watch/watch/watch.mood/watch_mood.py SIGNS and SHOUT; skill-maestro hindsight.py NOT_OWNER).
r"wrong|incorrect|why did you|why do we|stop (doing|being|making)|i asked|i never|again\b|you (still|keep)|"
r"still (not|doesn|broken)|do not do|didn'?t work|doesn'?t work|does not work|not working|you removed|"
r"undo|revert|nope|no[,.!] )", re.I)
CLAIM = re.compile(r"\b(not true|you said|you claimed|that'?s not (right|true)|false|mistake|made that up|hallucinat)", re.I)
SIGNS = re.compile(r"still broken|doesn'?t work|does not work|not working|same error|\bagain\b|\bwtf\b|why does|!!", re.I)
SHOUT = re.compile(r"\b[A-Z]{4,}\b")
REJECT = ("The user doesn't want", "[Request interrupted", "User rejected", "The user rejected")
NOT_OWNER = ("<system-reminder>", "<command-", "<local-command", "<task-notification", "<agent-message",
"This session is being continued", "Caveat:", "<user-prompt-submit-hook", "[SYSTEM NOTIFICATION")
