"""Shared rules for goal_71 and goal_83 (same correction list as goal_71.CORR)."""
import re
CORR = re.compile(r"\b(i told you|i said|i already|that'?s not|that is not|not what i|you didn'?t|you did not|you forgot|wrong|incorrect|"
                  r"why did you|why do we|stop (doing|being|making)|i asked|i never|again\b|you (still|keep)|still (not|doesn|broken)|"
                  r"do not do|didn'?t work|doesn'?t work|does not work|not working|you removed|no[,.!] )", re.I)
ASSENT = re.compile(r"(yes|yeah|yep|ok|okay|sure|go|do it|proceed|continue|resume|fine|good|approve|[a-e0-9][,.)]?( |$)|all|both|keep|next|done)", re.I)
