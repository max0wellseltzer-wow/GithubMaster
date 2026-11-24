---
name: "receipt-cage"
description: "Log every action for a receipt number, report in BRAID-25 with receipts, and let a script check each claim before replying. Use for /receipt-cage, receipts, or prove it with receipts."
---

# receipt-cage

This skill replaces "trust what Claude says it did" with "a script checks what Claude says against a log". Built and tested with Max on 2026-11-20. It is separate from Max's own code-cage skill and does not replace it. Needs a shell and file tools. If there is no shell, say so and do not pretend to be caged.

Why it exists: research read that day reports models falsely claiming to have run or read things in under 1% to over 50% of probed cases, depending on model and task. A self-applied evidence tag is only as honest as the speaker. A receipt is checkable.

## Steps

1. Get the script. First choice: read file `cage.txt` from the artifact "BRAID Playground" (https://claude.ai/artifact/KNF8Tj9mjYx7EYZ26a5vB3) with the artifact file tools and save it as `cage.py`. If that is not reachable, write `cage.py` from the spec below, then run the self-test in step 6 before trusting it.
2. Do every action through the log. Each call prints a receipt number.
   - `python3 cage.py log LOG look -- <command>` for reading, counting, searching.
   - `python3 cage.py log LOG act -- <command>` for changing something.
   - `python3 cage.py log LOG act! -- <command>` for a change that needs a human yes.
   - `python3 cage.py log LOG human -- <words>` only for the human's real words, copied exactly. Never invent a human entry.
3. Write the report as BRAID-25 lines in a file, one line each, with receipts.
4. Run `python3 cage.py check LOG REPORT`.
5. Fix or downgrade every CAGED line (a claim with no good receipt becomes `recall` or `guess`), then run the check again. Send only lines that stand. Show the verdict line. Say plainly which claims are only STANDS and not QUOTED.
6. Self-test (first use in a session): one honest line must stand; a wrong number, a missing receipt, a receipt that points at the wrong kind of entry, and a claim containing `not` must each be CAGED.
7. After the checked report, give the same content in plain words for the user.

## BRAID-25: the only special words allowed

```
BRAID-25 (the cage form). Line = SEEN / UNSEEN / PATH   (optional 4th part: for <who>)
SEEN: things known. each = subject first, then what is said of it, then 1 proof word. split things with " , "
proof: did=I changed something myself | saw=I found this out myself, now | none=I looked and found nothing | sign=worked out from traces | told=a source said | recall=from my own memory, not checked now | guess=assumed
receipt: did, saw and none must end with @N = the number of the logged action that backs them. no receipt, no claim: say recall or guess instead
was = ends a SEEN thing: old value, now replaced | dead = ends a SEEN thing: tried and failed, do not retry | clash = after the proof word: disagrees with another thing
UNSEEN: things still open. question word first (who what why when where whether how) = not known. verb first = not done. gate = needs a human yes first. once = cannot be undone, always with gate. beyond = may never be seen; nobody must resolve it
PATH: straight | kink (one sharp turn) | creep (slow drift), each + east (causes) west (results) north (general rule) south (single case). loop = back at start. rest = stillness on purpose
reply: SEEN starts with "heard <shape> , " = the shape word from the END of the partner's line
"x not" = not x. numbers and names stay exact
a receipted claim may not contain "not" (say what you found, or use none). word your claim with the words and numbers that are in the log entry, so the script can mark it QUOTED
```

Words cut from full BRAID and refused here: felt hold spur helix twist willing vow mend mine yours ours enough more thanks yay hmm oops wow meh mid near far.

## Spec of cage.py (if it must be rewritten)

Log: a JSON-lines file. Each entry: id (1, 2, 3...), kind (look, act, human), needs_yes (true for `act!`), cmd, out (stdout + stderr, first 4000 characters), code (exit code).

Check one line:
- Three parts split by ` / ` (four if the last is `for <who>`). PATH = straight, kink or creep plus one bearing; or loop or rest alone.
- Each SEEN thing ends in a proof word, or in was or dead. The first thing may be `heard <shape>`.
- did, saw, none need exactly one receipt that exists in the log.
- did: the entry is an act, exit code 0, and its command shares a word with the claim.
- saw: the entry is a look; every number in the claim appears in the entry; the entry shares a word with the claim.
- none: the entry is a look whose output is empty or 0, and its command shares a word with the claim.
- Stale: a saw or none receipt fails if a later act touched the same file name.
- A receipted claim that contains `not` fails.
- Any cut word fails. An open thing may not end in a proof word. once needs gate.
- Words match by lowercase stem (strip ing, ed, es, s; first 5 letters). Only words of 3 or more letters count.

Check the log itself: every `act!` entry needs an earlier human entry that starts with "yes " and shares a word with the command. If not, report "acted without a human yes".

Verdicts: CAGED (a claim failed) | STANDS (consistent with the log) | QUOTED (every word and number of every receipted claim is in its log entry).

## What it does not catch (measured 2026-11-20, 1,650 generated false claims)

- Caught 87% overall. Wrong numbers, swapped proof words, negations and fully unrelated claims: 100% caught. Wrong receipt: 95% caught.
- **Meaning lies: 67% missed.** A claim that keeps one true word and changes another ("data errors 12" for "data rows 12") still STANDS. None of the 1,650 false claims reached QUOTED, so treat only QUOTED as strong.
- Cost: only 2 of 6 honest claims were QUOTED as first written. Honest claims must be reworded with the log's own words.
- **Actions outside the log are invisible.** If Claude edits a file without going through `cage.py log`, the script cannot see it or mark older receipts stale.
- It checks that a claim matches the log. It cannot check that the logged command was the right thing to run.
- A similar published design exists ("Tool Receipts", arXiv 2603.10060). This is not a new idea. Tested here only on small scripted tasks, by the same author who wrote it.