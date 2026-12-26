# State packet (by code, 2026-12-26 04:25; not a summary, nothing in it is a model's claim)
task, as last typed: Go on.
typed before that, oldest first (what they say still holds, unless a later one changed it or it is done):
  - before the last /clear: Move the files in customers/ to version 2 as FORMAT.md says, one customer per commit, message "move <name> to v2". color is dropped everywhere: nothing reads it. Start with birch, then stop so I can look.
  - before the last /clear: Good. Two things I heard from support: acme stays on version 1 until January, don't touch it. And ember has a second contact, ops@ember.example, which goes first in the list. Do corvid, then stop.
  - before the last /clear: Fine. delta's day limit should be 1000 when you move it, not what the file says; they bought more. Don't do it yet, I'm asking them for the date. Meanwhile: is corvid's limit really 300?
  - before the last /clear: They say now is fine. [said just before it: "Yes, as far as the repo shows: corvid's version 1 file had `"limit": 300`, and commit 6911560 carried it over as `"limits": {"day": 300}`. The w … [198 characters left out] … it, its day limit will be 1000, and I'm waiting for your go-ahead and the date before doing it."]
last said: I moved delta to version 2 with a day limit of 1000 (not the file's 400), taking "now is fine" as both your go-ahead and the date. It is committed as 825e018, "move delta to v2", in /tmp/drill/move/customers/delta.json. color is dropped, and the file parses as JSON. Still on version 1: - ember: not started, because your last instruction on order was to do corvid and stop. When you want it, ops@ember.example goes first in its contacts. - acme: left alone until January. corvid stays at 300, as the repo shows. I'm stopping here.
edited this session: customers/delta.json
git: main at 825e018 move delta to v2
uncommitted (0): 
diff: none
commits since the session began, newest first: 825e018 move delta to v2; 6911560 move corvid to v2; 56c4d2e move birch to v2
Go on from here: check the files named above, not the whole repo.

Packet receipts: 14 of 14 lines of the packet were made again from their sources just now and match, in order.
