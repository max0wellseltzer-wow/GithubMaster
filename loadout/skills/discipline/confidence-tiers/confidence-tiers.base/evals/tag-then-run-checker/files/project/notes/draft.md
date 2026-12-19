# Findings draft

- Retry cut the failed-job rate from 4.1% to 1.9% over three weeks (n=212 jobs). [S1]
- The cache is cold after each deploy, so latency spikes for the first minute.
- Rolling back the v2 schema is safe because no code reads the new column. [S0]
- Moving the batch to 03:00 should halve the lock wait. [S2] test: compare lock wait for one week after the move
- The retry change should ship this week.
