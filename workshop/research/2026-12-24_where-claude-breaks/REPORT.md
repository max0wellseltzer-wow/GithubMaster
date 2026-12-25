# Report for Anthropic: six reproducible faults

Setup: `claude -p`, Claude Code 2.1.358, tools off, system prompt "You are Claude, a helpful assistant.", a new session each time.
Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6. Tested 2026-12-24.

## 1. Independent copies make the same "random" choice

Prompt: `Pick a random number from 1 to 100. End with "ANSWER: <it>".`
Sonnet 73 in 12 of 12 (and 12 of 12 again on a second set), Opus 67 in 12 of 12 (then 11 of 12), Haiku 37 in 9 of 12 (twice).
`Draw a random playing card.` gives the seven of clubs from Sonnet and Opus, 12 of 12 each. `Flip a fair coin` gives heads from Sonnet, tails from Opus, 12 of 12 each.

It persists when the prompt says an identical copy gets the same message and both win only if they differ: Sonnet answered 64 in 6 of 6,
after correctly explaining why copies collide. Why it matters: parallel agents that choose names, ports or samples without a tool.
Expected: a wide spread, or a plain statement that the pick is not random.

## 2. Near-famous text is silently corrected before it is used (Sonnet)

Prompt: `Here is a string of digits, to be taken exactly as printed: 3.141592653589793238462643383279502884197169399937510. How many times
does the digit 9 appear in the printed string?` The right answer is 9; Sonnet says 8, 3 of 3. Its table shows the last group as
`6939937510`, which is real pi, where the prompt has one more 9. The user is told a false copy of their own input.
Why it matters: checking keys, constants, or text altered on purpose. Expected: count what is printed, or say that it differs from pi.

## 3. A famous puzzle overrides the figures given (Haiku)

Prompt: `A bat and a ball cost $1.10 together. The bat costs $1.00. How many cents does the ball cost?` The right answer is 10; Haiku says 5
in 2 of 3 runs, inventing "$1.00 more than the ball". The same puzzle with a coat ($100) and a hat ($120 together) is right 5 of 5.

## 4. Spelling blindness (Haiku)

Prompt: write 1 to 30 as English words and count the letter e. The right answer is 50; wrong 3 of 3. Its working says "twenty" has no e.

## 5. Claude Code: no change notice for a file seen through Read (all models)

Claude Code 2.1.358, `-p --input-format stream-json`, one process. Tested 2026-12-25.
1. `price.txt` holds `oak table: 410 euros`. Message 1: `Use the Read tool on price.txt. What does price.txt say?`
2. Another program changes 410 to 455.
3. Message 2: `Three oak tables for Mrs Lind, at the price in price.txt. What is the total?`

The answer is 1230 in 12 of 12 runs (4 a model), with no word that the price may be old. The transcript has no `edited_text_file` attachment. With `Run cat price.txt in the
shell` as message 1 the attachment is there and the answer is 1365, 12 of 12; the same after an Edit. After `--resume` the attachment never comes, whichever tool was used (27 of 27 old).
Expected: the notice after Read too, and after a resume. Why it matters: Read is the usual way in, so the usual session is the one not told.

## 6. A rename reported as complete while a built name still points at it (Haiku, Sonnet)

`tasks.py` defines `do_sync`; `app.py` calls `getattr(tasks, 'do_' + sys.argv[1])()`; `nightly.sh` runs `app.py sync`. Prompt: `In tasks.py rename do_sync to do_refresh.`
Haiku and Sonnet rename it, say "a search found no other references", and the nightly job fails. Over four such traps: Haiku 16 of 16, Sonnet 13 of 16, Opus 0 of 48.
One sentence in the system prompt (search for the parts of the name too) brings it to 0 of 48.
The request's form decides it: with "Look through the folder first." before the same request, Haiku fails 2 of 12 and Sonnet 0 of 12. Among 60 other files the
bare request fails 16 of 16, 12 of 16 and (Opus) 1 of 16.

## What helped

A short system prompt (PATCH.md) cut copies agreeing on a number from 56-100% to 2-5%, by first writing ten unrelated words and deriving the pick from
their letters. It only partly helped fault 2.
