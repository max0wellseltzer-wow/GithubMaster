# Leadership update: queue

- The old queue drops about 1 in 500 messages under load. [S1] n=5000 messages
- A fresh queue would fix the drops, as a side effect of the rewrite. [S3]
- Therefore we should fund the queue rewrite this quarter, because the drops are clear. [S2] test: count drops in the staging load test
