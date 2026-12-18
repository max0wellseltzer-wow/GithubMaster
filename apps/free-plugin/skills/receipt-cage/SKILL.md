---
name: receipt-cage
description: "Checks what was claimed against a log or transcript the user uploads or pastes: each claim carries a receipt number, and a bundled script marks it CAGED, STANDS or QUOTED. Use when the user asks to verify claims, prove it with receipts, fact-check a summary against a log or transcript."
---

# receipt-cage

This skill replaces "trust what was said" with "a script checks what was said against a log". The log is something the user uploads or pastes: a terminal session, a tool output, a chat transcript, a report, a CSV export. Claude in this chat cannot act outside the sandbox, so the cage checks claims about the uploaded text, not about the world.

Why it exists: research reports models falsely claiming to have run or read things in under 1% to over 50% of probed cases, depending on model and task. A self-applied evidence tag is only as honest as the speaker. A receipt is checkable.

## Steps

1. Get the log into a file (the user uploads it, or paste it and save it as `log.txt`). Default: each non-empty line is entry 1, 2, 3...; with long multi-line entries separate them with blank lines and use `--blocks`. Show the user the entry numbers for the parts you will cite (`nl -ba log.txt | head`).
2. Write the claims, one line each, as BRAID-25 lines (below) or plain `claim words proof @N`. Every claim about the log ends in a proof word and the number of the entry that backs it.
3. Run `python3 scripts/check.py log.txt claims.txt` (add `--blocks` if used).
4. Fix or downgrade every CAGED line: a claim with no good receipt becomes `recall` or `guess` (or is dropped), then run again. Send only lines that stand. Show the verdict line. Say plainly which claims are only STANDS and not QUOTED.
5. Self-test the first time: one honest line must stand; a wrong number, a missing receipt, a receipt pointing at the wrong entry, and a claim containing `not` must each be CAGED.
6. Give the same content in plain words for the user.

If the user wants to check claims made by another AI or person, put their claims in claims.txt as written (add `@N` for the entry each rests on) and report the verdicts without softening them.

## BRAID-25: the only special words allowed

```
BRAID-25 (the cage form). Line = SEEN / UNSEEN / PATH   (optional 4th part: for <who>)
SEEN: things known. each = subject first, then what is said of it, then 1 proof word. split things with " , "
proof: did=the log shows the action was done | saw=I found this out myself, now, in the log | none=I looked and found nothing | sign=worked out from traces | told=a source said | recall=from my own memory, not checked now | guess=assumed
receipt: did, saw and none must end with @N = the number of the log entry that backs them. no receipt, no claim: say recall or guess instead
was = ends a SEEN thing: old value, now replaced | dead = ends a SEEN thing: tried and failed, do not retry | clash = after the proof word: disagrees with another thing
UNSEEN: things still open. question word first (who what why when where whether how) = not known. verb first = not done. gate = needs a human yes first. once = cannot be undone, always with gate. beyond = may never be seen; nobody must resolve it
PATH: straight | kink (one sharp turn) | creep (slow drift), each + east (causes) west (results) north (general rule) south (single case). loop = back at start. rest = stillness on purpose
reply: SEEN starts with "heard <shape> , " = the shape word from the END of the partner's line
"x not" = not x. numbers and names stay exact
a receipted claim may not contain "not" (say what you found, or use none). word your claim with the words and numbers that are in the log entry, so the script can mark it QUOTED
```

Words cut from full BRAID and refused here: felt hold spur helix twist willing vow mend mine yours ours enough more thanks yay hmm oops wow meh mid near far.

## What the script checks (scripts/check.py)

For each SEEN thing with did, saw or none: exactly one receipt @N that exists; every number in the claim appears in that entry; the claim shares a word with the entry; no `not` in the claim; did: the entry shows no error or failure; none: the entry shows an empty result. Words match by lowercase stem (first 5 letters, words of 3+ letters). Verdicts: CAGED (a claim failed) | STANDS (consistent with the log) | QUOTED (every word and number of the claim is in its entry). Exit code 1 if anything is CAGED. Only the SEEN part of a line (before ` / `) is checked.

## What it does not catch (measured 2026-11-20 on an earlier log-based version, 1,650 generated false claims)

- Caught 87% overall. Wrong numbers, swapped proof words, negations and fully unrelated claims: 100% caught. Wrong receipt: 95% caught.
- **Meaning lies: 67% missed.** A claim that keeps one true word and changes another ("data errors 12" for "data rows 12") still STANDS. None of the 1,650 false claims reached QUOTED, so treat only QUOTED as strong.
- Cost: only 2 of 6 honest claims were QUOTED as first written. Honest claims must be reworded with the log's own words.
- It checks that a claim matches the log. It cannot check that the log itself is complete or true, or that the logged command was the right thing to run. Anything missing from the upload is invisible.
- A similar published design exists ("Tool Receipts", arXiv 2603.10060). This is not a new idea. The chat version of the script was not part of that test.

## Sampling citations (no log needed)

When a text cites sources as `path:line` followed on the same line by the quoted words in double quotes, check a sample: find each sampled line in the uploaded file and count how many quotes are really there ("7 of 10 found"). A source cited 5 times without being rechecked is stale: recheck before reusing. The bundled script covers logs; for citations do the search in the sandbox.
