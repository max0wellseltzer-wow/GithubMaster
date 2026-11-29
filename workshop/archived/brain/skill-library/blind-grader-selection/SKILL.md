---
name: blind-grader-selection
description: Selects calibration moments from a transcript without the subject choosing them. Use this whenever a session's own claims about honoring a rule are in question.
---

# blind-grader-selection

1. Pick moments by a seeded random draw over transcript files.
2. Give each moment to a fresh-chat grader outside this family.
3. Record HONORED, LAPSED or CANT-TELL.
4. Keep this session's self-score out of the result.

Parents: transcript-miner (read every transcript) x one-ahead-claims (claims before evidence) x BLIND CALIBRATION graders select

Status: Method only: not yet tested on this project.
