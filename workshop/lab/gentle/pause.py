"""pause: the spacing dial of a real session, at three scales. Seconds: a PreToolUse hook waits before every tool
call, not at all, 3 seconds, or 10. Minutes and an hour: the same job done in two sittings of one kept session
(look, then mend), with 1 minute, 6 minutes or 65 minutes of silence between them; the rows say what the second
sitting read from the cache and what it had to write again. What is counted: the list price of the whole job."""
import sys

KIND = "live dial (hook)"
DIAL = "spacing"
BET = ("A pause before every tool call changes the seconds and nothing else: tokens and cost stay inside the "
       "noise between runs, because every pause here is far inside the cache window. Two sittings cost more than "
       "one go. A silence of 6 minutes costs the same as 1 minute, because these sessions write a 1-hour cache; "
       "after 65 minutes the second sitting writes the whole context again and costs clearly more.")
MEANS = "Time between steps is free inside the cache window; on its own it saves nothing either."


def waits(seconds: int) -> dict:
    hook = {"type": "command", "command": f'"{sys.executable}" -c "import time; time.sleep({seconds})"'}
    return {"settings": {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [hook]}]}}}


ARMS = {"no pause": {}, "3 s before every tool call": waits(3), "10 s before every tool call": waits(10),
        "two sittings, 1 min apart": {"sittings": 60}, "two sittings, 6 min apart": {"sittings": 360},
        "two sittings, 65 min apart": {"sittings": 3900, "runs": 2}}
URGENT, GENTLE = "no pause", "10 s before every tool call"
