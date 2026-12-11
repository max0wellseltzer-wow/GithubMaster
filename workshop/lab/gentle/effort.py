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
MEANS = ("On one easy job with haiku, low effort passed as often as high and cost a third less, mostly through "
         "fewer turns. On the harder job in the depth model the same setting left work undone: the saving is "
         "real only where the job is within reach of the lower setting.")
EDGE = ("of the gap between high and low (1.46), thinking tokens were 0.34, other output 0.21, cache reads 0.62 "
        "and cache writes 0.30: two fewer turns did more than the thinking itself (2026-12-10)")

# `effortLevel` takes low to xhigh. Set to "max" it ran like the default (2026-12-10: 640 thinking tokens, between
# medium and high), so max goes in through CLAUDE_CODE_EFFORT_LEVEL, which the docs say takes every level.
ARMS = {"max effort": {"env": {"CLAUDE_CODE_EFFORT_LEVEL": "max"}},
        **{f"{level} effort": {"settings": {"effortLevel": level}} for level in ("xhigh", "high", "medium", "low")}}
URGENT, GENTLE = "high effort", "low effort"
