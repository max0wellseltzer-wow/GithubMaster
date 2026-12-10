"""effort: the intensity dial of a real session. `effortLevel` in its settings is set to high, medium or low, and
the same small repair job is given to each. What is counted: the list price of the whole session."""
KIND = "live dial (launch setting)"
DIAL = "intensity"
BET = ("Low effort thinks less at each step and the job still passes, so it costs less than high. It will not "
       "take more turns on a job this small.")
MEANS = "Match how hard each step is thought to how hard the step is; a small job does not need the top setting."

ARMS = {f"{level} effort": {"settings": {"effortLevel": level}} for level in ("high", "medium", "low")}
URGENT, GENTLE = "high effort", "low effort"
