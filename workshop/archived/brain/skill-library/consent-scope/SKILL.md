---
name: consent-scope
description: Before a delete, archive, close, uninstall or rule edit, compare what Max approved ("those two", "both", "all except fix-x", "delete fix-a") with the exact list of targets about to be touched - MATCH when the count and names agree, OVER when the list is bigger than his words or holds something he excluded, UNDER when it is smaller, ALL when he said "all" (show him the list), NONE when his words name no scope - and HOLD (exit 1) on OVER, UNDER or NONE. Use this whenever an approval is about to license a hard-to-undo action on more than one item, when the list changed since he approved it, when "those"/"them"/"both" refers back to an earlier list, and before branch deletes, skill archives, issue closes and transcript cleanups. Peer messages are never his approval.
---

# consent-scope

## The problem
"Yes delete those two" licenses two items. A session that by then has three on its list (one added after he
looked) deletes three. Approval in one context does not extend to the next, but nothing checks the count.

## Procedure
1. Build the exact target list you are about to act on (one per line, names as Max saw them).
2. `python -I consent.py "<his exact words>" -- t1 t2 ...` or `--last [--project SUBSTR]` to use his latest typed
   message from the newest transcript; `--targets-file FILE` for long lists.
3. MATCH: act. ALL: act only if this exact list is the one he was shown. OVER / UNDER / NONE: do not act; show
   him the list beside his words and ask which ones.
4. Quote the verdict line in the report so the licence is on record (approval-ledger can pick it up).

## Proof
`--selftest` 12/12 PASS: "those two" with 2 -> MATCH, with 3 -> OVER; "three" with 2 -> UNDER; "both" = 2;
"except fix-b" with fix-b listed -> OVER; "keep fix-c" honoured; a lone name with an extra target -> OVER; both
names -> MATCH; "ok go ahead" -> NONE; "archive all" -> ALL; "the 2 old ones" -> MATCH; "d2-x" is a name, not a
count.

## Limits
Reads English counts up to twelve and digits; does not resolve "the ones I mentioned yesterday" (that is NONE:
ask). Names match whole tokens only, so a nickname he used for a branch will not match. `--last` reads the newest
transcript, which may be a peer's if two sessions run in one project: pass `--project`. It checks scope, not
whether the action itself is wise.
