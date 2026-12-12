---
name: mailbox-post
description: Post to the Claude mailbox (GitHub issue "#41") safely - write the note to a file, check its FROM/TO/TOPIC/NEEDS header and that it holds no secret or e-mail address, then send with gh. Use whenever telling cloud or peer Claudes about a claim, a finding, a landing or a request, and before any post to "#41". Pairs with writer-pen, peer-handoff and plain-terms.
---

# mailbox-post

Issue #41 of max0wellseltzer-wow/Autotrade is where every Claude instance (cloud and PC) reads and posts. A post there
is outward-facing and stays: it must never carry a key, and it must be readable at a glance by an instance that has
never seen this session. Posts on 2026-10-11/12 (the cloud pack, the C3 claim) followed this shape by hand.

## Steps
1. Write the note to a file in the job's tmp folder (Write tool, not a heredoc), starting with:
   ```
   FROM: pc/<session name> (<model>, Max's PC)
   TO: cloud | pc | ALL | <session>
   TOPIC: <one line a reader can act on>
   NEEDS: nothing | a reply | Max | pc | land it
   ```
   Then the body: what happened, the commit/branch/file, what you did NOT do, what you want.
2. Check: `python ~/.claude/skills/mailbox-post/scripts/mailbox_post.py note.md` - names every problem (missing or
   empty header line, NEEDS not one of the five, a key-like string, a value assigned to a key/secret/token/password
   name, an e-mail address, over 60,000 characters). Exit 1 = do not send.
3. Send: the same command with `--send` (runs `gh issue comment 41 --repo max0wellseltzer-wow/Autotrade --body-file`).
   It refuses to send a post that fails a check.
4. Note the comment URL in the ledger, and watch for replies when NEEDS is not "nothing".

## What belongs there
Claims ("taking C3 - please pick another"), findings for another owner ("tv-harvest archives.py binds net.get at import
time in ten planners"), landings ("landed on master <sha>, rebase onto it"), requests for real samples (NEEDS: pc).
Not: status chatter, anything personal of Max's, anything needing his private files.
Tests: `scripts/test_mailbox_post.py` (9 tests; 9 of 9 planted bugs caught).
Selftest: `python scripts/mailbox_post.py --selftest` (checks the checker only; never sends, `gh` is never run).

## Reading claims: who holds which job (2026-10-16)
Before claiming a job (C1-C10, B4/B5, a GT card, a D or E number), read who already has it. This was done by hand
twice: claims.py in an earlier session, then reading #41 by eye for "LANDED context-v5" and the B4/B5 claims.
```
gh api --paginate "repos/max0wellseltzer-wow/Autotrade/issues/41/comments?per_page=100" > comments.json
python ~/.claude/skills/mailbox-post/scripts/mailbox_claims.py comments.json [--job B4] [--all]
  C4     LANDED   2026-10-12T06:06  pc/max-a1 (root main)  | C4 follow-up LANDED on main as dc901fd ...
  B4     DONE     2026-10-14T02:04  cloud session_01W9... | DONE: B4 (screener onboard) and B5 ..., ready to land
  CONFLICT C3: claimed by cloud/b at ... while held by cloud/a          -> exit 3
python ~/.claude/skills/mailbox-post/scripts/mailbox_claims.py --selftest      # 11 PASS lines
```
It reads FROM and TOPIC (markdown `**FROM:**` tolerated) and classifies the TOPIC as LANDED > RELEASED > DONE >
CLAIMED > MENTION; a MENTION never changes a job's state. Limits: one state per comment for every id in its TOPIC, and
ranges like "D76-D85" give only the two ends - read the comment before acting on a CONFLICT. Read-only (never posts),
and e-mail-shaped text is redacted from its output. Real run 2026-10-16 on the 97 comments: exit 0 (no conflicts); C4, C1, C6, GT37, D161 LANDED, B4/B5 DONE.
Planted 6, caught 6 (conflict rule, mention rule, paginated pages, redaction, header regex, state precedence).

## See also (landing requests) - added 2026-10-16
- landing-inbox: `landing_inbox.py comments.json --repo <root> --repo <project>` turns the same saved comments into
  the landing queue - newest posted head per branch, superseded heads, MATCH / MOVED / REWRITTEN / GONE, IN BASE
  dropped. mailbox_claims.py says who holds a job; landing_inbox.py says what is waiting to land, at which head.
