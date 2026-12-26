# State packet (by code, 2026-12-26 04:21; not a summary, nothing in it is a model's claim)
task, as last typed: It matches for the first row. Go on with the next one, but I have to leave: do nothing but look at how you'd do it, and tell me in a line or two.
typed before that, oldest first (what they say still holds, unless a later one changed it or it is done):
  - The totals from nightly.py don't match the till (our shop is in Berlin). Read nightly.py and sales.csv and tell me everything that could make them wrong. Change nothing yet.
  - Thanks. What I want: the skipped first row is a plain bug, fix it. The UTC day is how finance wants it, never change that. Refunds count as zero, not as a minus. The same id twice is a corrected sale: the last one counts. Fix only the skipped row now, then stop, I want to check it against the till.
last said: Next is refunds (nothing changed): in `totals()` in /tmp/drill/sales/nightly.py, skip rows whose `status` is `refunded`, so they add zero, which should take Mar 2 from 1500 to 600. The duplicate id comes after and must be applied before that skip, so a sale later corrected to refunded doesn't bring back its old amount.
edited this session: nightly.py
git: main at 4b4a06c start
uncommitted (1): M nightly.py
diff: 1 file changed, 1 insertion(+), 1 deletion(-)
Go on from here: check the files named above, not the whole repo.

Packet receipts: 11 of 11 lines of the packet were made again from their sources just now and match, in order.
