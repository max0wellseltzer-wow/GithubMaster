"""effort: the intensity dial of a real session. The effort level is set to max, xhigh, high, medium or low (four
through `effortLevel` in the settings, max through an environment variable) and the same small repair job is
given to each. The level is set once for the whole session: nothing here varies it step by step. Gentle here
means thinking less and finishing sooner, not going slower on the same budget. What it does to the depth of the
work is the depth model's question, not this one's. What is counted: the cost, as the CLI prices it, of the
whole session."""
KIND = "live dial (launch setting)"
DIAL = "intensity"
BET = ("Low effort thinks less at each step and the job still passes, so it costs less than high. It will not "
       "take more turns on a job this small.")
MEANS = ("On one easy job with haiku, low effort passed as often as high and cost 28% less, through fewer round "
         "trips to the model as much as through less thinking. On the harder job in the depth model the same "
         "setting left work undone: the saving is real only where the job is within reach of the lower setting.")
EDGE = ("of the gap between high and low (1.15), output was 0.47 (0.33 of it thinking), cache reads 0.43 and cache "
        "writes 0.25: 4.7 requests against 3.3. Medium against low is not called (0.118); high against medium is "
        "(under 0.001). 10 runs an arm: the 5 of the first run, which a rerun had replaced, were put back 2026-12-11. "
        "Max's five sessions started together on an opening no other arm shares, so each wrote it whole (about "
        "25,700 tokens): about 4.4 of its 28.7 is that")

# `effortLevel` takes low to xhigh. Set to "max" it ran like the default (2026-12-10: 640 thinking tokens, between
# medium and high), so max goes in through CLAUDE_CODE_EFFORT_LEVEL, which the docs say takes every level.
ARMS = {"max effort": {"env": {"CLAUDE_CODE_EFFORT_LEVEL": "max"}},
        **{f"{level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")}}
URGENT, GENTLE = "high effort", "low effort"
