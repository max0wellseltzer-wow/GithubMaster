# 55 fascinating tasks (2026-12-14)

Max: "do 55 fascinating tasks that interest you beyond objective measure", then "increase quality, accuracy and
intelligence". Five bands of 11, run at once; each entry gives the command and the number, marked DONE, FOUND
or FIXED. Code changes went into existing pieces (red selftest first, then green); nothing new was installed.

| Band | File | Shipped into GithubMaster |
|---|---|---|
| Soup engines | `soup.md` | matter.py: census entropy, per-generation kill count, per-seed nursery, pantry-count fix |
| Bench & proof | `bench.md` | mutantsGHM: no-op canary, Wilson 95% interval on every share; 3 weak selftests strengthened |
| Find & remember | `find.md` | recall.absent, reads.hash, recall.dupe (NCD), recall.leitner, index.vocab, recent.files, entropy.zlib |
| Watch, checks, guards | `watch.md` | watch.churn `reedited()` shared with watch.retro; layout guard names itself when it refuses |
| Wonders (laws from the wide world) | `wonders.md`, `wonders.py` | measurements only; `python -B wonders.py` reprints every number |

The bands checked each other. The sharpest catch: band 4 added a relative-churn column (Nagappan & Ball 2005) to
watch.churn, and band 5 measured that same signal on GithubMaster's held-out history at AUC 0.30, worse than
chance, against 0.74 for absolute churn. The column came back out. The streak gene held up from every angle:
8 of 8 history soups evolved it, and the newest 300 commits give it 16x the base rate (wonders 10).
