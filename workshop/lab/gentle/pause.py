"""pause: the spacing dial of a real session, at three scales. Seconds: a PreToolUse hook waits before every tool
call, not at all, 3 seconds, or 10. Minutes and an hour: a job done in two sittings of one kept session (look
and write notes, then mend), with 1 minute, 6 minutes or 65 minutes of silence between them; the rows say what
the first request after the silence read from the cache and what it had to write again.

The 6-minute silence cost the same as the 1-minute one (2026-12-10): these sessions write a 1-hour cache. So two
more arms set the cache to live 5 minutes (CLAUDE_CODE_PROMPT_CACHE_TTL=5m), which puts the window's edge
between 1 minute and 6. The second bet, written before their run: with a 5-minute cache, the second sitting 6
minutes later reads almost nothing from the cache and writes the whole context again, and the job costs clearly
more than the same two sittings 1 minute apart.

Three things a skeptic found here (2026-12-11), each checked against the transcripts:
- every two-sittings figure first shown counted the first sitting twice (a resumed session reports the whole
  session so far). The rows were rebuilt from the transcripts: 7.7, not 13.2;
- the two-sittings arms do a different job from the one-go arm: the first sitting is told to write NOTES.md, and
  alone costs 5.5, more than the whole one-go job (3.0). The second sitting alone costs 2.2. So "two sittings
  cost more" is the price of the notes and the split together, and they are not told apart here;
- the 5-minute-cache arms did not start alike: all five "6 min apart" sessions started together on a cold cache
  and wrote the whole opening in their first sitting, before any silence; four of the five "1 min apart" ones
  found it cached. The 10.2 against 8.1 is mostly that. After the 6-minute silence the first request still read
  23,531 tokens (about 70% of the context: the opening every session here shares, kept alive by the sessions
  beside it) and wrote about 9,600 again (the session's own tail). A session alone was not measured.
What is counted: the cost, as the CLI prices it, of the whole job."""
import sys

KIND = "live dial (hook)"
DIAL = "spacing"
BET = ("A pause before every tool call changes the seconds and nothing else: tokens and cost stay inside the "
       "noise between runs, because every pause here is far inside the cache window. Two sittings cost more than "
       "one go. A silence of 6 minutes costs the same as 1 minute, because these sessions write a 1-hour cache; "
       "after 65 minutes the second sitting writes the whole context again and costs clearly more.")
MEANS = ("A pause inside the cache window was not shown to cost or to save (5 runs a side). A silence past the "
         "window cost this session only its own tail, because other sessions kept the shared opening alive.")


def waits(seconds: int) -> dict:
    hook = {"type": "command", "command": f'"{sys.executable}" -c "import time; time.sleep({seconds})"'}
    return {"settings": {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [hook]}]}}}


ARMS = {"no pause": {}, "3 s before every tool call": waits(3), "10 s before every tool call": waits(10),
        "two sittings, 1 min apart": {"sittings": 60}, "two sittings, 6 min apart": {"sittings": 360},
        "two sittings, 65 min apart": {"sittings": 3900, "runs": 2},
        "5-minute cache, two sittings 1 min apart": {"sittings": 60, "env": {"CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}},
        "5-minute cache, two sittings 6 min apart": {"sittings": 360, "env": {"CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}}}
URGENT, GENTLE = "no pause", "10 s before every tool call"
