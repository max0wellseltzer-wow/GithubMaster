# prophet x claims.ahead: the meter (child 02, built 2026-12-15)

`python -B loadout/checks/claims/claims.ahead/claims_ahead.py --replay T.jsonl ...` replays transcripts turn by turn
(deck's lace/prophet way) and answers the line claims.ahead had as "Measured: not measured":
how often it fires, and how often the next person prompt reads as a correction after a fired turn and after a quiet one.

First reading, one cloud transcript (this soup's own session, 31 person turns):

    turns 31; claims.ahead fired on 0/31 = 0%
    next prompt reads as a correction: after a fired turn 0/0, after a quiet turn 16/31 = 52%

What it says: on this session claims.ahead never fired, so it cost nothing and caught nothing. The correction proxy
(CORRECTS, words such as no / still / why / wrong) reads 52% of quiet turns as corrections, so it is a loose proxy:
a lift is only worth reading on many transcripts. Next: run it over Max's PC transcripts
(`%USERPROFILE%\.claude\projects\*\*.jsonl`), where hundreds of sessions are kept.
