---
name: green-after-red
description: Find mailbox comments that reported a red, failed or refused state whose resolution was never posted - a later comment naming the same sha, wave or branch and saying green, passed, landed or fixed - so stale red news stops being copied into plans and blocker lists. Use this whenever a plan or a session lists a blocker taken from the mailbox, at session start after reading issue 41, after fixing anything that was reported red, and before telling Max something is blocked. Pairs with packet-claim-verify, plan-vs-git and mailbox-post.
---

# green-after-red

Learned on 2026-10-17. On 2026-10-13 at 04:30Z the PC reported "wave 3 merged, check red, 3 failed" on #41. About an
hour later the fixes landed, and root commit d989e87 records the run as green. No green report was ever posted. On
2026-10-16 a cloud session still asked "wave 3 red?", and on 2026-10-17 the V9 spec and the plan both listed "wave 3
is red" as a blocker. Max then ordered "Wave 3 must be completed", though the work had been done four days earlier.

## The tool

`green_after_red.py`, stdlib plus `gh`, `--selftest` 1/1. The self-test covers 5 comments.

```
python green_after_red.py --live max0wellseltzer-wow/Autotrade 41
python green_after_red.py comments.json        # saved `gh api --paginate .../issues/41/comments`
python green_after_red.py --selftest
```

It lists every red comment whose keys (shas, "wave N", branch names) never reappear in a later comment that says
green, passed, landed or fixed, newest first, with the comment's link.

## What to do with each hit

1. Check the key against git (plan-vs-git) and the project's checks.
2. If the red was resolved, post the resolution on #41: the sha, the check line, and whether you re-ran it or only
   read the record.
3. If it is still red, it is a real blocker. Name it with the hit's link.

## Limits

- The match is by key. A green comment that names the fix sha but not the red one's key is missed. Name both when
  posting.
- A comment that mentions "failed" in passing (for example "failed loads recorded") is a false red. Read each hit
  before posting.
